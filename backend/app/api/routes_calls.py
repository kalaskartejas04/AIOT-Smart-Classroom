from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from backend.app.core.database import get_db
from backend.app.core.security import mask_phone_number
from backend.app.models.models import Call, Student, Attendance, AbsenceReason, CallTranscript
from backend.app.schemas.schemas import (
    CallResponse,
    CallUpdateRequest,
    TranscriptResponse,
    AbsenceReasonResponse,
    TeacherTransferResponse,
    TimelineEvent
)

router = APIRouter(prefix="/api/calls", tags=["Calls"])

def build_call_timeline(call: Call) -> List[TimelineEvent]:
    events: List[TimelineEvent] = []
    
    # 1. Student marked absent
    student = call.student
    base_time = call.created_at or datetime.utcnow()
    att_time = base_time
    events.append(TimelineEvent(
        time=att_time.strftime("%H:%M"),
        timestamp=att_time.isoformat(),
        title="Student marked absent",
        description=f"{student.student_name if student else 'Student'} (Roll {student.roll_number if student else '—'}) marked ABSENT for today's session.",
        type="attendance"
    ))

    # 2. Parent call initiated
    start_time = call.started_at or call.created_at
    events.append(TimelineEvent(
        time=start_time.strftime("%H:%M"),
        timestamp=start_time.isoformat(),
        title="Parent call initiated",
        description=f"Automated voice call dispatched to {mask_phone_number(call.parent_phone)} via Twilio Voice API.",
        type="call"
    ))

    # 3. Parent answered & Announcement played
    if call.answered_at or call.started_at or len(call.transcripts) > 0 or call.call_status in ["in-progress", "completed", "CALLING", "CALL_COMPLETED", "RESPONDED_REASON_GIVEN", "RESPONDED_TEACHER_REQUESTED", "RESPONDED_NOT_TALKED"]:
        ans_time = call.answered_at or call.started_at or start_time
        events.append(TimelineEvent(
            time=ans_time.strftime("%H:%M"),
            timestamp=ans_time.isoformat(),
            title="Parent answered",
            description="Parent connected to call.",
            type="call"
        ))
        events.append(TimelineEvent(
            time=ans_time.strftime("%H:%M"),
            timestamp=ans_time.isoformat(),
            title="Absence announcement played",
            description=f"Natural AI voice announcement played in {call.language} requesting reason for absence.",
            type="speech"
        ))

    # 4. Parent provided reason & reason saved
    for t in call.transcripts:
        if t.speaker == "PARENT" and not t.text.startswith("Requested to speak") and not t.text.startswith("Declined teacher transfer"):
            events.append(TimelineEvent(
                time=t.timestamp.strftime("%H:%M"),
                timestamp=t.timestamp.isoformat(),
                title="Parent provided reason",
                description=f'Parent stated: "{t.text}"',
                type="speech"
            ))

    if call.reason and call.reason.reason_status == "GIVEN":
        r_time = call.reason.created_at or start_time
        events.append(TimelineEvent(
            time=r_time.strftime("%H:%M"),
            timestamp=r_time.isoformat(),
            title="Reason saved",
            description=f"AI categorized absence as {call.reason.category or 'Reason'}. Summary: {call.reason.AI_summary or call.reason.original_parent_response}",
            type="reason"
        ))

    # 5. Teacher transfer requested & initiated
    if call.teacher_requested or (call.transfers and len(call.transfers) > 0):
        tr = call.transfers[0] if call.transfers else None
        req_time = tr.requested_at if tr else (call.ended_at or start_time)
        events.append(TimelineEvent(
            time=req_time.strftime("%H:%M"),
            timestamp=req_time.isoformat(),
            title="Parent requested class teacher",
            description="Parent indicated desire to speak directly with Class Teacher Prof. Madhuri Desai.",
            type="teacher"
        ))
        events.append(TimelineEvent(
            time=req_time.strftime("%H:%M"),
            timestamp=req_time.isoformat(),
            title="Teacher transfer initiated",
            description="Twilio bridging call via <Dial> verb to Class Teacher.",
            type="teacher"
        ))

        if tr and (tr.transfer_status in ["CONNECTED", "answered"] or tr.connected_at):
            conn_time = tr.connected_at or req_time
            events.append(TimelineEvent(
                time=conn_time.strftime("%H:%M"),
                timestamp=conn_time.isoformat(),
                title="Teacher answered",
                description="Class teacher answered and connected with parent.",
                type="teacher"
            ))
        elif tr and tr.transfer_status in ["UNAVAILABLE", "no-answer", "busy", "failed"]:
            events.append(TimelineEvent(
                time=req_time.strftime("%H:%M"),
                timestamp=req_time.isoformat(),
                title="Teacher unavailable",
                description=f"Class teacher could not be reached ({tr.transfer_status}). Polite notice played to parent.",
                type="teacher"
            ))
    elif any("Declined" in t.text for t in call.transcripts):
        events.append(TimelineEvent(
            time=(call.ended_at or start_time).strftime("%H:%M"),
            timestamp=(call.ended_at or start_time).isoformat(),
            title="Teacher transfer declined",
            description="Parent declined connecting to class teacher. Polite farewell played.",
            type="speech"
        ))

    # 6. Call completed
    if call.ended_at or call.call_status in ["completed", "CALL_COMPLETED"]:
        end_time = call.ended_at or start_time
        events.append(TimelineEvent(
            time=end_time.strftime("%H:%M"),
            timestamp=end_time.isoformat(),
            title="Call completed",
            description=f"Call ended successfully. Duration: {call.duration}s.",
            type="complete"
        ))
    elif call.call_status in ["no-answer", "busy", "failed", "canceled", "NO_RESPONSE"]:
        events.append(TimelineEvent(
            time=(call.ended_at or start_time).strftime("%H:%M"),
            timestamp=(call.ended_at or start_time).isoformat(),
            title=f"Call outcome: {call.call_status}",
            description=f"Telephony session terminated with status: {call.call_status}",
            type="call"
        ))

    # Sort events by timestamp
    events.sort(key=lambda e: e.timestamp)
    return events

def format_call_response(call: Call) -> CallResponse:
    student = call.student
    transcripts = [
        TranscriptResponse(
            transcript_id=t.transcript_id,
            speaker=t.speaker,
            text=t.text,
            timestamp=t.timestamp
        )
        for t in call.transcripts
    ]

    reason_resp = None
    if call.reason:
        reason_resp = AbsenceReasonResponse(
            reason_id=call.reason.reason_id,
            call_id=call.reason.call_id,
            reason_status=call.reason.reason_status,
            category=call.reason.category,
            original_parent_response=call.reason.original_parent_response,
            original_language=call.reason.original_language,
            AI_summary=call.reason.AI_summary,
            confidence=call.reason.confidence
        )

    transfer_resp = None
    teacher_req = getattr(call, "teacher_requested", False)
    transfer_stat = getattr(call, "teacher_transfer_status", "none")

    if call.transfers and len(call.transfers) > 0:
        tr = call.transfers[0]
        transfer_resp = TeacherTransferResponse(
            transfer_id=tr.transfer_id,
            call_id=tr.call_id,
            teacher_name=tr.teacher.teacher_name if tr.teacher else "Madhuri Desai Mam",
            requested_at=tr.requested_at,
            transfer_status=tr.transfer_status,
            connected_at=tr.connected_at
        )
        teacher_req = True
        transfer_stat = tr.transfer_status.lower()

    # Determine parent_response display
    p_resp = getattr(call, "parent_response", None)
    if not p_resp or p_resp == "Not Responded":
        if teacher_req:
            p_resp = "Responded - Teacher Requested"
        elif call.reason and call.reason.reason_status == "GIVEN":
            p_resp = "Responded - Reason Given"
        elif call.call_status in ["RESPONDED_NOT_TALKED", "Answered"]:
            p_resp = "Answered - No Response"
        elif call.call_status in ["in-progress", "completed", "CALL_COMPLETED"]:
            p_resp = "Responded"
        else:
            p_resp = "Not Responded"

    # Determine absence reason display
    a_reason = getattr(call, "absence_reason", None)
    if not a_reason and call.reason and call.reason.category:
        a_reason = call.reason.category.capitalize()

    # Determine normalized call status
    c_status = call.call_status
    if c_status == "CALL_COMPLETED":
        c_status = "completed"
    elif c_status == "CALLING":
        c_status = "in-progress" if call.answered_at else "ringing"
    elif c_status == "NO_RESPONSE":
        c_status = "no-answer"
    elif c_status.startswith("RESPONDED_"):
        c_status = "in-progress"

    timeline = build_call_timeline(call)

    return CallResponse(
        # 15 Required Communication Fields
        student_id=call.student_id,
        student_name=student.student_name if student else "Unknown",
        roll_number=student.roll_number if student else 0,
        parent_phone=mask_phone_number(call.parent_phone),
        attendance_date=getattr(call, "attendance_date", None) or call.created_at.date(),
        attendance_status=getattr(call, "attendance_status", "ABSENT"),
        call_sid=getattr(call, "call_sid", None) or call.call_id,
        call_status=c_status,
        parent_response=p_resp,
        absence_reason=a_reason,
        language=call.language,
        teacher_requested=teacher_req,
        teacher_transfer_status=transfer_stat,
        call_start_time=call.started_at or call.created_at,
        call_end_time=call.ended_at,
        call_duration=call.duration,

        # Backwards-compatible aliases & details
        call_id=call.call_id,
        parent_name=student.parent_name if student else "Unknown",
        started_at=call.started_at,
        answered_at=call.answered_at,
        ended_at=call.ended_at,
        duration=call.duration,
        retry_count=call.retry_count,
        created_at=call.created_at,
        transcripts=transcripts,
        reason=reason_resp,
        transfer=transfer_resp,
        timeline=timeline
    )

@router.get("", response_model=List[CallResponse])
def get_calls(
    target_date: Optional[str] = Query(None, description="Date in YYYY-MM-DD"),
    call_status: Optional[str] = Query(None, description="Filter by status"),
    limit: Optional[int] = Query(50, description="Max calls to return"),
    db: Session = Depends(get_db)
):
    query = db.query(Call).options(
        joinedload(Call.student),
        joinedload(Call.reason),
        joinedload(Call.transcripts),
        joinedload(Call.transfers)
    ).order_by(Call.created_at.desc())
    if target_date:
        try:
            d = datetime.strptime(target_date, "%Y-%m-%d").date()
            query = query.filter(Call.created_at >= datetime.combine(d, datetime.min.time()))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")

    if call_status:
        query = query.filter(Call.call_status == call_status)

    if limit and limit > 0:
        calls = query.limit(limit).all()
    else:
        calls = query.all()
    return [format_call_response(c) for c in calls]

@router.get("/live", response_model=List[CallResponse])
def get_live_calls(db: Session = Depends(get_db)):
    """
    Returns active calls currently in progress.
    """
    active_statuses = [
        "queued",
        "initiated",
        "ringing",
        "in-progress",
        "CALLING",
        "RESPONDED_TEACHER_REQUESTED",
        "TEACHER_CONNECTING",
        "TEACHER_CONNECTED"
    ]
    calls = db.query(Call).options(
        joinedload(Call.student),
        joinedload(Call.reason),
        joinedload(Call.transcripts),
        joinedload(Call.transfers)
    ).filter(Call.call_status.in_(active_statuses)).order_by(Call.created_at.desc()).all()
    return [format_call_response(c) for c in calls]

@router.get("/{call_id}", response_model=CallResponse)
def get_call_detail(call_id: str, db: Session = Depends(get_db)):
    call = db.query(Call).filter(Call.call_id == call_id).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call record not found")
    return format_call_response(call)

@router.patch("/{call_id}", response_model=CallResponse)
@router.put("/{call_id}", response_model=CallResponse)
async def update_call_record(call_id: str, req: CallUpdateRequest, db: Session = Depends(get_db)):
    """
    Allows a teacher to edit a call's status, absence reason category, reason status, notes, or language.
    Broadcasts updates over WebSocket to sync active dashboards in real-time.
    """
    call = db.query(Call).filter(Call.call_id == call_id).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call record not found")

    # 1. Update reason category & status
    target_category = req.category or req.absence_reason
    if target_category is not None:
        call.absence_reason = target_category.capitalize() if target_category else None
        
        reason = db.query(AbsenceReason).filter(AbsenceReason.call_id == call.call_id).first()
        if not reason:
            reason = AbsenceReason(
                call_id=call.call_id,
                reason_status=req.reason_status or ("GIVEN" if target_category else "NOT_PROVIDED"),
                category=target_category.upper() if target_category else None,
                AI_summary=req.notes or f"Teacher manual entry: {target_category}",
                original_parent_response=f"Manual update by Class Teacher: {target_category}",
                confidence=1.0
            )
            db.add(reason)
        else:
            if target_category:
                reason.category = target_category.upper()
                reason.reason_status = req.reason_status or "GIVEN"
            if req.notes is not None:
                reason.AI_summary = req.notes
            if req.reason_status is not None:
                reason.reason_status = req.reason_status

    elif req.notes is not None:
        reason = db.query(AbsenceReason).filter(AbsenceReason.call_id == call.call_id).first()
        if reason:
            reason.AI_summary = req.notes
        else:
            reason = AbsenceReason(
                call_id=call.call_id,
                reason_status=req.reason_status or "GIVEN",
                category="OTHER",
                AI_summary=req.notes,
                confidence=1.0
            )
            db.add(reason)

    if req.reason_status is not None and not target_category and not req.notes:
        reason = db.query(AbsenceReason).filter(AbsenceReason.call_id == call.call_id).first()
        if reason:
            reason.reason_status = req.reason_status

    # 2. Update call status
    if req.call_status is not None:
        call.call_status = req.call_status
        if req.call_status in ["completed", "CALL_COMPLETED", "resolved"] and not call.ended_at:
            call.ended_at = datetime.utcnow()
            if call.started_at:
                call.duration = max(call.duration, int((call.ended_at - call.started_at).total_seconds()))

    # 3. Update parent response
    if req.parent_response is not None:
        call.parent_response = req.parent_response

    # 4. Update language
    if req.language is not None:
        call.language = req.language

    # 5. Add audit transcript entry for teacher manual edit
    if req.notes or target_category or req.call_status:
        edit_desc = []
        if target_category:
            edit_desc.append(f"Category: {target_category}")
        if req.notes:
            edit_desc.append(f"Notes: {req.notes}")
        if req.call_status:
            edit_desc.append(f"Status: {req.call_status}")
        
        transcript = CallTranscript(
            call_id=call.call_id,
            speaker="TEACHER",
            text=f"Teacher updated call record ({', '.join(edit_desc)})"
        )
        db.add(transcript)

    db.commit()
    db.refresh(call)

    # 6. Broadcast real-time WebSocket update
    try:
        from backend.app.websocket.connection_manager import manager
        await manager.broadcast_call_event("call_status_update", {
            "call_id": call.call_id,
            "student_id": call.student_id,
            "roll_number": call.student.roll_number if call.student else 0,
            "student_name": call.student.student_name if call.student else "",
            "parent_name": call.student.parent_name if call.student else "",
            "language": call.language,
            "call_status": call.call_status,
            "parent_response": call.parent_response,
            "absence_reason": call.absence_reason,
            "duration": call.duration,
            "retry_count": call.retry_count,
            "message": "Teacher updated call record",
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception:
        pass

    return format_call_response(call)
