#!/usr/bin/env python3
"""Reproducible, source-only inventory and isolated STRICT draft gate evidence.

No existing DB is read, no human approval is asserted, and no learners are created.
Creates a disposable empty DB, stages all current content blocked and runs the
separate read-only content reporter against it. Not a report of a live server.
"""
from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, json, os, subprocess, sys, tempfile, re

ROOT=Path(__file__).resolve().parents[1]

def sha(data): return hashlib.sha256(data).hexdigest()
def payload_hash(obj): return sha(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def write_csv(path, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='bezshpor-source-audit-') as tmp:
        os.environ.update(DATABASE_URL='sqlite:///'+tmp+'/drafts.db',BETA_MODE='true',BETA_LOCAL_TEST='false',
            PUBLICATION_MODE='commercial',BETA_RELEASE_READY='false',BETA_TTS_ENABLED='false',
            JWT_SECRET='synthetic-inventory-'+os.urandom(24).hex(),MEDIA_DIR=tmp+'/media')
        sys.path.insert(0,str(ROOT/'backend'))
        from sqlalchemy import select,func
        from app.database import Base,engine,SessionLocal
        from app import models as m,skill_bank,check_bank
        from app.seed import TOPICS_SEED
        from app.lectures import get_lecture
        from app.beta_drafts import stage
        Base.metadata.create_all(engine)
        content=[];topics=[];visuals=[];curriculum=[]
        with SessionLocal.begin() as db:
            for topic in TOPICS_SEED:
                db.add(m.Topic(**{k:v for k,v in topic.items() if hasattr(m.Topic,k)}))
            db.flush();added=stage(db)
            assert added=={'tasks':1560,'segments':484},added
            assert db.scalar(select(func.count(m.User.id)))==0
            assert db.scalar(select(func.count(m.ContentRelease.id)))==0
            assert db.scalar(select(func.count(m.RightsBasis.id)))==0
        for topic in TOPICS_SEED:
            tid=topic['id'];lecture=get_lecture(tid);practice=list(skill_bank.variants(topic));checks=list(check_bank.variants(topic))
            curriculum.append(dict(topic_id=tid,track=topic['exam_type']+':'+topic['subject'],title=topic['title'],
                project_skills=topic.get('description',''),project_kim_number=topic.get('kim_number',''),
                target_exam_year=2027,official_index='https://fipi.ru/'+topic['exam_type']+'/demoversii-specifikacii-kodifikatory',
                exact_codifier_mapping='NOT_VERIFIED: current specification/codebook ZIP could not be downloaded',
                scope='Project descriptions and KIM numbers are source claims, NOT confirmed FIPI mapping',
                gap='Check all skill codes and coverage against 2027 primary documents; 52 topic names do not prove full coverage'))
            topics.append(dict(topic_id=tid,title=topic['title'],exam=topic['exam_type'],subject=topic['subject'],
                segments=len(lecture['segments']),practice=len(practice),assessment=len(checks),
                lecture_sha256=payload_hash(lecture),practice_sha256=payload_hash(practice),assessment_sha256=payload_hash(checks),
                human_editorial_review='NOT_PERFORMED',rights='UNVERIFIED',strict_release='BLOCKED'))
            for seg in lecture['segments']:
                if seg.get('widget'):
                    visuals.append(dict(category='lecture_visual',ref=seg['id'],source='Current lecture widget payload + site/app/modules/widgets.js',
                        source_version=payload_hash(seg['widget']),license='UNKNOWN',evidence='Exact source payload hash; no external image file is inferred',
                        gap='No commissioned-work/author rights evidence supplied; renderer and explanatory figures need editorial approval'))
                content.append(dict(kind='lecture_segment',ref=seg['id'],topic_id=tid,source='backend/app/lectures.py + imported lecture modules',
                    version=payload_hash(seg),source_payload_sha256=payload_hash(seg),license='UNKNOWN',
                    evidence='User supplied source archive; exact current payload hash',gap='No authorship/rights agreement or human approval supplied'))
            for name,rows,bank in [('practice',practice,skill_bank),('assessment',checks,check_bank)]:
                for row in rows:
                    content.append(dict(kind=name,ref=row['family_id'],topic_id=tid,source='backend/app/'+bank.__name__.split('.')[-1]+'.py',
                        version=bank.VERSION,source_payload_sha256=payload_hash(row),license='UNKNOWN',
                        evidence='User supplied generator; independently recomputed keys in pytest suite',
                        gap='Automated correctness checks do not prove legal rights, full editorial quality or official FIPI alignment'))
        write_csv(a.output/'topics-52.csv',topics);write_csv(a.output/'content-provenance.csv',content)
        write_csv(a.output/'curriculum-scope-52.csv',curriculum)
        # Invoke the same read-only CLI which is delivered for an operator's real DB.
        engine.dispose();before=sha(Path(tmp+'/drafts.db').read_bytes())
        target=a.output/'strict-draft-readiness.json'
        if target.exists():target.unlink()
        run=subprocess.run([sys.executable,str(ROOT/'scripts/beta_content_report.py'),'--output',str(target),'--require-ready'],capture_output=True,text=True)
        assert run.returncode==2,(run.returncode,run.stdout,run.stderr)
        assert sha(Path(tmp+'/drafts.db').read_bytes())==before,'Read-only CLI modified database'
        report=json.loads(target.read_text());report['scope']='SYNTHETIC source-only empty DB; NOT LIVE BETA; zero users, rights bases and releases'
        report['read_only_cli_verified']=True
        target.write_text(json.dumps(report,ensure_ascii=False,indent=2))
        assert report['counts']['topics']==52 and report['counts']['tasks']==1560 and not report['readiness']['ready']
        assert len(report['readiness']['blocked_topics'])==52 and len(report['readiness']['exams'])==8
        # All files in the original code scope; generated delivery evidence excluded.
        assets=[]
        for path in sorted(ROOT.rglob('*')):
            if not path.is_file():continue
            rel=path.relative_to(ROOT)
            if any(x in rel.parts for x in ('__pycache__','.pytest_cache','.git','build','delivery','.beta-local')):continue
            if path.suffix.lower() in ('.db','.pyc','.sqlite','.woff','.woff2','.ttf','.otf','.eot') or '.db-' in path.name:continue
            if path.name.startswith('.env') and not path.name.endswith('.example'):continue
            if rel.parts[0] not in ('backend','site','scripts'):continue
            is_katex='vendor/katex' in rel.as_posix()
            assets.append(dict(path=rel.as_posix(),sha256=sha(path.read_bytes()),bytes=path.stat().st_size,
                category='third_party_code' if is_katex else 'source_code_or_asset',
                source='Attached project plus this delivery changes; not independent authorship proof',
                source_version=sha(path.read_bytes()),
                license_evidence='site/app/vendor/katex/LICENSE (bundled notice; not independently revalidated)' if is_katex else 'Not established by file existence',
                ownership_status='UNVERIFIED' if not is_katex else 'BUNDLED_LICENSE_PRESENT',
                gap='Check employment/commissioning/source history and all inline illustrations/mascots before release' if not is_katex else 'Review license scope and version before distribution'))
        write_csv(a.output/'source-assets.csv',assets)
        # Explicit categories requested by task 9. Missing licenses/voice contracts
        # are gaps, never replaced with an assertion that we own these objects.
        categorized=list(visuals)
        for name in ['pifagor','bayt']:
            path=ROOT/'site/app/mascots.js'
            categorized.append(dict(category='character',ref=name,source='site/app/mascots.js',source_version=sha(path.read_bytes()),
                license='UNKNOWN',evidence='Current source hash; docs/characters descriptions are not a rights contract',
                gap='Author identity and rights transfer/permission not supplied'))
        for item in json.loads((ROOT/'scripts/source-font-manifest.json').read_text()):
            name=item['path'];parts=Path(name).parts
            license_path='site/vendor/fonts/'+parts[-2]+'/OFL.txt' if 'vendor/fonts/' in name else 'site/app/vendor/katex/LICENSE'
            categorized.append(dict(category='font_manifest_only',ref=name,source='Original user archive; binary excluded from delivery',
                source_version=item['sha256'],license='Bundled notice only: '+license_path,
                evidence='Manifest hash from preceding delivery; restoration script validates supplied original archive',
                gap='Font binary not redistributed; upstream version and complete license scope require review'))
        from app.config import settings
        for subject,voice in [('math',settings.YANDEX_TTS_VOICE_MATH),('inf',settings.YANDEX_TTS_VOICE_INF)]:
            categorized.append(dict(category='voice',ref=subject+':'+voice,source='backend/app/config.py defaults; provider integration only',
                source_version=sha((ROOT/'backend/app/config.py').read_bytes()),license='UNKNOWN; provider agreement not supplied',
                evidence='Configuration is present, but no real voice recording or accepted audio asset was supplied',
                gap='Real model/version, permissions, processing terms and pronunciation acceptance absent; external TTS remains disabled'))
        categorized.extend(dict(category='text_registry',ref=x['kind']+':'+x['ref'],source=x['source'],source_version=x['source_payload_sha256'],
            license=x['license'],evidence=x['evidence'],gap=x['gap']) for x in content)
        categorized.extend(dict(category='code_or_asset_registry',ref=x['path'],source=x['source'],source_version=x['source_version'],
            license=x['license_evidence'],evidence=x['ownership_status'],gap=x['gap']) for x in assets)
        write_csv(a.output/'asset-categories.csv',categorized)
        dependencies=[]
        for source in ['backend/requirements.txt','backend/requirements-tools.txt']:
            for line in (ROOT/source).read_text().splitlines():
                line=line.strip()
                if line and not line.startswith('#'):
                    dependencies.append(dict(requirement=line,source=source,source_version=sha((ROOT/source).read_bytes()),
                        license='NOT independently audited in this delivery',gap='Resolve and audit an exact production lock/SBOM before deployment'))
        write_csv(a.output/'dependency-scope.csv',dependencies)
        summary=dict(scope='SYNTHETIC SOURCE ONLY',topics=len(topics),segments=sum(x['segments'] for x in topics),
            practice=sum(x['practice'] for x in topics),assessment=sum(x['assessment'] for x in topics),
            current_bank_versions=[skill_bank.VERSION,check_bank.VERSION],content_records=len(content),source_files=len(assets),
            category_records=len(categorized),lecture_visual_records=len(visuals),curriculum_rows=len(curriculum),
            strict_ready_topics=0,strict_ready_mock_modes=0,users=0,rights_bases=0,releases=0,
            font_binaries_in_delivery=0,source_fonts_in_manifest=38,real_audio_verified=False,
            original_ids_888_899='Original database not supplied; synthetic migration regression only',
            external_fipi_similarity='NOT PERFORMED; no official task bank corpus imported')
        (a.output/'inventory-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
        print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
