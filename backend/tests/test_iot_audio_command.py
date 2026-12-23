import pytest
import io
import wave
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app

client = TestClient(app)

def test_iot_status_endpoint():
    res = client.get('/api/iot/status')
    assert res.status_code == 200
    data = res.json()
    assert 'device_id' in data
    assert 'oled_lines' in data

def test_iot_button_confirm_calls():
    res = client.post('/api/iot/command', json={'action': 'CONFIRM_CALLS'})
    assert res.status_code == 200
    data = res.json()
    assert data['success'] is True
    assert data['action'] == 'CONFIRM_CALLS'

def test_iot_button_ptt_record():
    res = client.post('/api/iot/command', json={'action': 'PTT_RECORD'})
    assert res.status_code == 200
    data = res.json()
    assert data['success'] is True

def test_iot_audio_command_empty():
    res = client.post('/api/iot/audio-command', content=b'')
    assert res.status_code == 200
    data = res.json()
    assert data['success'] is False
