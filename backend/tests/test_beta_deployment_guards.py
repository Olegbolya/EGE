"""Configuration checks are not a production deployment or legal approval."""
import pytest
from cryptography.fernet import Fernet
from app import beta
from app.config import settings

@pytest.fixture
def ready(monkeypatch,tmp_path):
    values=dict(BETA_MODE=True,BETA_LOCAL_TEST=False,BETA_RELEASE_READY=True,BETA_LLM_ENABLED=False,
        BETA_TTS_ENABLED=False,PUBLICATION_MODE='commercial',PUBLIC_BASE_URL='https://beta.example.invalid',
        CORS_ORIGINS='https://beta.example.invalid',JWT_SECRET='synthetic-'+('a'*40),
        LEGAL_DOCS_VERSION='synthetic-test-version',LEGAL_EXECUTOR_FIO='SYNTHETIC',LEGAL_EXECUTOR_INN='SYNTHETIC',
        LEGAL_CONTACT_EMAIL='example@example.invalid',LEGAL_POSTAL_ADDRESS='SYNTHETIC',LEGAL_DOCS_DATE='2026-12-30',
        BETA_ERASURE_LEDGER_KEY=Fernet.generate_key().decode(),BETA_ERASURE_LEDGER_DIR=str(tmp_path/'ledger'),
        MEDIA_DIR=str(tmp_path/'media'),BETA_ERASURE_POLICY_REF='SYNTHETIC-NOT-AN-APPROVAL',
        BETA_MONITOR_TOKEN='synthetic-'+('b'*40),BETA_BACKUP_STATUS_FILE=str(tmp_path/'monitor/status.json'),
        BETA_BACKUP_RETENTION_DAYS=14,BETA_LOG_RETENTION_DAYS=7)
    for key,value in values.items():monkeypatch.setattr(settings,key,value)
    monkeypatch.setattr(beta,'legal_document',lambda name:'Synthetic document, not legal approval')
    beta.validate_beta_settings()

@pytest.mark.parametrize('key,value',[
    ('BETA_ERASURE_LEDGER_KEY',''),('BETA_ERASURE_POLICY_REF',''),('BETA_ERASURE_LEDGER_DIR',''),
    ('BETA_MONITOR_TOKEN','short'),('BETA_BACKUP_STATUS_FILE',''),('BETA_BACKUP_RETENTION_DAYS',0),('BETA_LOG_RETENTION_DAYS',31)])
def test_missing_prerequisites_cannot_open_real_release(ready,monkeypatch,key,value):
    monkeypatch.setattr(settings,key,value)
    with pytest.raises(RuntimeError):beta.validate_beta_settings()


def test_ledger_cannot_be_inside_media(ready,monkeypatch):
    monkeypatch.setattr(settings,'BETA_ERASURE_LEDGER_DIR',settings.MEDIA_DIR+'/ledger')
    with pytest.raises(RuntimeError):beta.validate_beta_settings()
