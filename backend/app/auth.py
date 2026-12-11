"""Local accounts and server-side sessions. No client chooses its own role."""
import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from .settings import STORAGE

COOKIE='vericlaim_session'


def password_hash(password):
    salt=secrets.token_hex(16)
    digest=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,maxmem=64*1024*1024).hex()
    return f'scrypt${salt}${digest}'


def password_matches(password,encoded):
    try:
        algorithm,salt,expected=encoded.split('$')
        if algorithm!='scrypt': return False
        actual=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,maxmem=64*1024*1024).hex()
        return secrets.compare_digest(actual,expected)
    except (ValueError,TypeError): return False


def bootstrap_manager(repository):
    username=os.getenv('MANAGER_USERNAME','gestionnaire').strip().lower()
    existing=repository.user_by_name(username)
    if existing:
        if existing['role']!='manager': raise RuntimeError('Configured manager name belongs to a client account')
        return
    password=os.getenv('MANAGER_BOOTSTRAP_PASSWORD') or secrets.token_urlsafe(24)
    repository.create_user(username,password_hash(password),'manager')
    # Operator-only file, outside the web directory, never emitted to logs/API.
    STORAGE.mkdir(parents=True,exist_ok=True)
    path=STORAGE/'manager-access.json'
    if not path.exists():
        with path.open('x',encoding='utf-8') as output:
            json.dump({'username':username,'password':password,'role':'manager'},output)
        try:path.chmod(0o600)
        except OSError:pass


def new_session(repository,user):
    token=secrets.token_urlsafe(32)
    expires=(datetime.now(timezone.utc)+timedelta(hours=12)).isoformat()
    repository.create_session(hashlib.sha256(token.encode()).hexdigest(),user['user_id'],expires)
    return token


def authenticate(request,repository):
    configured=os.getenv('APP_ACCESS_TOKEN','')
    bearer=request.headers.get('authorization','')
    if configured and bearer and secrets.compare_digest(bearer,'Bearer '+configured):
        return {'user_id':'service-manager','username':'service','role':'manager'}
    token=request.cookies.get(COOKIE,'')
    user=repository.session_user(hashlib.sha256(token.encode()).hexdigest()) if token else None
    if not user: raise HTTPException(401,'Connexion requise')
    check_origin(request)
    return user


def check_origin(request):
    if request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        allowed=set(os.getenv('APP_ORIGINS','http://localhost:3000,http://127.0.0.1:3000,http://localhost:13000,http://127.0.0.1:13000').split(','))
        if origin and origin not in allowed: raise HTTPException(403,'Origine non autorisée')


def require_manager(user):
    if user['role']!='manager': raise HTTPException(403,'Accès gestionnaire requis')


def claim_access(repository,identifier,user):
    workflow=repository.workflow(identifier)
    if user['role']!='manager' and workflow['owner_id']!=user['user_id']:
        raise HTTPException(404,'Dossier absent')
    return workflow
