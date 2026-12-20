"""Local journal and Windows-user-bound encrypted session. No credentials in package."""
import ctypes
from contextlib import contextmanager
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import sqlite3


def data_root():
    root = Path(os.environ.get('MC_IMPORTER_DATA_DIR') or Path(os.environ['LOCALAPPDATA']) / 'MonsieurCuisineImporterEN')
    root.mkdir(parents=True, exist_ok=True)
    return root


def protect(data, decrypt=False):
    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]
    buf = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    target = Blob()
    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    func = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    func.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    func.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    if not func(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise OSError('The saved session could not be decrypted. Sign in again with this Windows account.')
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        kernel.LocalFree(target.data)


class Session:
    def __init__(self, root):
        self.path = root / 'session.bin'

    def load(self):
        if not self.path.exists():
            return None
        return json.loads(protect(self.path.read_bytes(), decrypt=True))

    def save(self, cookies):
        # Stable across renewed WordPress sessions; opaque fallback is session scoped.
        identity = next((c['name'] + ':' + c['value'].split('|')[0] for c in cookies
                         if c['name'].startswith('wordpress_logged_in_')), None)
        identity = identity or json.dumps(sorted((c['name'], c['value']) for c in cookies))
        data = {'account_key': hashlib.sha256(identity.encode()).hexdigest(), 'cookies': cookies}
        temporary = self.path.with_suffix('.tmp')
        temporary.write_bytes(protect(json.dumps(data).encode()))
        os.replace(temporary, self.path)
        return data

    def clear(self):
        self.path.unlink(missing_ok=True)


class Journal:
    def __init__(self, root):
        self.path = root / 'imports.sqlite'
        with self.connect() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS jobs (account TEXT, digest TEXT, data TEXT NOT NULL, PRIMARY KEY(account,digest))')

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.execute('PRAGMA synchronous=FULL')
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def get(self, account, digest):
        with self.connect() as conn:
            row = conn.execute('SELECT data FROM jobs WHERE account=? AND digest=?', (account, digest)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, account, digest, job):
        with self.connect() as conn:
            conn.execute('INSERT INTO jobs VALUES (?,?,?) ON CONFLICT(account,digest) DO UPDATE SET data=excluded.data',
                         (account, digest, json.dumps(job, ensure_ascii=False)))

    def recent(self, account):
        with self.connect() as conn:
            rows = conn.execute('SELECT data FROM jobs WHERE account=? ORDER BY rowid DESC LIMIT 20', (account,)).fetchall()
        return [json.loads(row[0]) for row in rows]

    def forget(self, account, digest):
        with self.connect() as conn:
            conn.execute('DELETE FROM jobs WHERE account=? AND digest=?', (account, digest))
