# -*- coding: utf-8 -*-
"""小さな共通の関数（ハッシュ、git）。"""
from pathlib import Path
import hashlib
import unicodedata


def _sha256(path):
    p = Path(path)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def nfc(name):
    return unicodedata.normalize("NFC", str(name))


def find_file(folder, name):
    """folder の下の name の実際のパス。そのままの名前で無ければ、名前を NFC にそろえて突き合わせる。

    Mac から来たファイル名は NFD（濁点を分けた形）のことがあり、書誌の NFC の名前とはそのままでは合わない（C66）。
    どちらも無ければ folder / name。
    """
    path = Path(folder) / name
    if path.exists():
        return path
    cur = Path(path.anchor)
    for part in path.parts[1 if path.anchor else 0:]:
        nxt = cur / part
        if not nxt.exists():
            try:
                nxt = next((p for p in sorted(cur.iterdir()) if nfc(p.name) == nfc(part)), None)
            except OSError:  # フォルダでない、無い、中の一覧を読めない
                return path
            if nxt is None:
                return path
        cur = nxt
    return cur


def _git(*a):
    import subprocess
    try:
        r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8")
        return r.stdout.strip() if r.returncode == 0 else None
    except OSError:
        return None
