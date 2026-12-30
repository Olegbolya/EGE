"""Archive bounds and font exclusion for the DISPOSABLE rehearsal, not deployment."""
from pathlib import Path
import importlib.util, stat, zipfile
import pytest
P=Path(__file__).parents[2]/'scripts/check_round3_recovery.py'
spec=importlib.util.spec_from_file_location('release_rehearsal',P)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


@pytest.mark.parametrize('path',['site/app/a.woff2','site/app/a.ttf','backend/.env','backend/test.db','backend/__pycache__/x.pyc','delivery/a.txt',''])
def test_runtime_secrets_fonts_and_generated_files_excluded(path):
    assert not mod.code_file(path)


@pytest.mark.parametrize('name',['EGE-main/../backend/app/main.py','/etc/passwd','EGE-main/backend/../../bad.py','EGE-main/backend/a\\b.py'])
def test_unsafe_archive_paths_refused(tmp_path,name):
    z=tmp_path/'bad.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr(name,'no execution')
    with pytest.raises(ValueError):mod.copy_archive(z,tmp_path/'out')


def test_links_refused_and_source_only_copied(tmp_path):
    z=tmp_path/'link.zip';i=zipfile.ZipInfo('EGE-main/backend/app/main.py');i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16
    with zipfile.ZipFile(z,'w') as f:f.writestr(i,'/etc/passwd')
    with pytest.raises(ValueError):mod.copy_archive(z,tmp_path/'out')
    z=tmp_path/'good.zip'
    with zipfile.ZipFile(z,'w') as f:
        f.writestr('EGE-main/backend/app/main.py','safe source fixture')
        f.writestr('EGE-main/site/a.woff2','not a real font')
        f.writestr('EGE-main/backend/.env','synthetic secret')
    mod.copy_archive(z,tmp_path/'good')
    assert list((tmp_path/'good').rglob('*'))
    assert (tmp_path/'good/backend/app/main.py').read_text()=='safe source fixture'
    assert not (tmp_path/'good/site/a.woff2').exists()
    assert not (tmp_path/'good/backend/.env').exists()
