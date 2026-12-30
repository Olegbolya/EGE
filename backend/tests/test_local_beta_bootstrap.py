"""Persistent local key setup is safe to rerun and never enables a real release."""
from pathlib import Path
import importlib.util
import pytest
spec=importlib.util.spec_from_file_location('local_beta_bootstrap',Path(__file__).resolve().parents[2]/'scripts/run_beta_local.py')
local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local)

def test_local_setup_uses_independent_stable_private_keys(tmp_path):
    root=tmp_path/'local'
    first=local.local_environment(root);second=local.local_environment(root)
    assert first==second and first['JWT_SECRET']!=first['BETA_ERASURE_LEDGER_KEY']
    assert first['BETA_RELEASE_READY']=='false' and first['BETA_LLM_ENABLED']=='false' and first['BETA_MONITOR_TOKEN']==''
    assert Path(first['BETA_ERASURE_LEDGER_DIR']).parent==root
    assert not Path(first['BETA_ERASURE_LEDGER_DIR']).is_relative_to(Path(first['MEDIA_DIR']))
    assert (root/'jwt.secret').stat().st_mode&0o077==0
    assert (root/'erasure.key').stat().st_mode&0o077==0

def test_local_setup_refuses_public_secrets_and_symlinks(tmp_path):
    root=tmp_path/'local';local.local_environment(root)
    (root/'erasure.key').chmod(0o644)
    with pytest.raises(ValueError,match='private'):local.local_environment(root)
    (root/'erasure.key').chmod(0o600)
    link=tmp_path/'alias';link.symlink_to(root,target_is_directory=True)
    with pytest.raises(ValueError,match='symlinks'):local.local_environment(link)