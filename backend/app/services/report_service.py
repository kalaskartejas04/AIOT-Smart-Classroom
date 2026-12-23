import io
from datetime import date, datetime
from typing import Optional
from sqlalchemy.orm import Session
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from backend.app.models.models import Student, Attendance, Call
from backend.app.core.security import mask_phone_number

class ReportService:
    @staticmethod
    def generate_attendance_excel(db: Session, target_date: Optional[date] = None) -> io.BytesIO:
        """
        Generates daily Excel export: Attendance_Report_DATE.xlsx
        Contains all audit and communication details with proper styling.
        """
        if not target_date:
            target_date = date.today()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f"Attendance_{target_date.strftime('%Y%m%d')}"

        # Title Block
        ws.merge_cells("A1:Q1")
        title_cell = ws["A1"]
        title_cell.value = "AIoT SMART CLASSROOM — DAILY ATTENDANCE & PARENT COMMUNICATION REPORT"
        title_cell.font = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
        title_cell.fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid") # Dark Blue
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 36

        # Subtitle Block
        ws.merge_cells("A2:Q2")
        sub_cell = ws["A2"]
        sub_cell.value = f"Date: {target_date.strftime('%d-%b-%Y')} | Class: TE-A | Class Teacher: Madhuri Desai Mam | Generated at: {datetime.utcnow().strftime('%H:%M UTC')}"
        sub_cell.font = Font(name="Calibri", size=11, italic=True, color="374151")
        sub_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[2].height = 22

        # Headers
        headers = [
            "Date",
            "Roll No",
            "Student Name",
            "Attendance",
            "Parent Name",
            "Parent Phone",
            "Call Status",
            "Language",
            "Reason Status",
            "Reason Category",
            "Original Parent Response",
            "AI Summary",
            "Teacher Requested",
            "Teacher Transfer Status",
            "Call Duration",
            "Retry Count",
            "Marked At"
        ]

        header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid") # Royal Blue
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        border_thin = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )

        ws.row_dimensions[4].height = 26
        for col_idx, header_text in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=header_text)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border_thin

        # Fetch records
        students = db.query(Student).filter(Student.active_status == True).order_by(Student.roll_number).all()

        current_row = 5
        for student in students:
            att = db.query(Attendance).filter(
                Attendance.student_id == student.student_id,
                Attendance.date == target_date
            ).first()

            call = db.query(Call).filter(
                Call.student_id == student.student_id,
                Call.created_at >= datetime.combine(target_date, datetime.min.time())
            ).first()

            att_status = att.status if att else "PRESENT"
            marked_time = att.marked_at.strftime("%H:%M:%S") if att else "—"

            call_status = call.call_status if call else ("NOT_CALLED" if att_status == "ABSENT" else "—")
            lang = call.language if call else student.preferred_language
            duration_str = f"{call.duration // 60:02d}:{call.duration % 60:02d}" if (call and call.duration) else "00:00"
            retries = call.retry_count if call else 0

            reason_status = "—"
            category = "—"
            orig_resp = "—"
            ai_sum = "—"
            if call and call.reason:
                reason_status = call.reason.reason_status
                category = call.reason.category or "—"
                orig_resp = call.reason.original_parent_response or "—"
                ai_sum = call.reason.AI_summary or "—"

            teacher_req = "No"
            transfer_status = "—"
            if call and call.transfers:
                teacher_req = "Yes"
                transfer_status = call.transfers[0].transfer_status

            # Cell styles based on attendance
            row_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            if att_status == "ABSENT":
                row_fill = PatternFill(start_color="FEF2F2", end_color="FEF2F2", fill_type="solid") # Soft red

            values = [
                target_date.strftime("%Y-%m-%d"),
                student.roll_number,
                student.student_name,
                att_status,
                student.parent_name,
                mask_phone_number(student.parent_phone),
                call_status,
                lang,
                reason_status,
                category,
                orig_resp,
                ai_sum,
                teacher_req,
                transfer_status,
                duration_str,
                retries,
                marked_time
            ]

            ws.row_dimensions[current_row].height = 22
            for col_idx, val in enumerate(values, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.fill = row_fill
                cell.font = Font(name="Calibri", size=10)
                cell.border = border_thin
                
                # Alignments
                if col_idx in [1, 2, 4, 7, 8, 9, 10, 13, 14, 15, 16, 17]:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")

                # Highlight specific statuses
                if col_idx == 4 and val == "ABSENT":
                    cell.font = Font(name="Calibri", size=10, bold=True, color="DC2626")
                elif col_idx == 7 and val == "CALL_COMPLETED":
                    cell.font = Font(name="Calibri", size=10, bold=True, color="16A34A")
                elif col_idx == 7 and val == "NO_RESPONSE":
                    cell.font = Font(name="Calibri", size=10, bold=True, color="EA580C")
                elif col_idx == 7 and val == "RESPONDED_NOT_TALKED":
                    cell.font = Font(name="Calibri", size=10, bold=True, color="D97706")
                elif col_idx == 14 and val == "CONNECTED":
                    cell.font = Font(name="Calibri", size=10, bold=True, color="16A34A")

            current_row += 1

        # Adjust column widths automatically
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.row in [1, 2]:
                    continue
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
