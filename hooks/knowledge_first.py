#!/usr/bin/env python3
"""UserPromptSubmit: recordatorio Knowledge-First si el cwd (o un padre) tiene .nexus/.

Reemplazo del hook bash inline (auditoria F5 #24): el `bash` del PATH en Windows puede
ser el stub de WSL (medido: fallaba tras 17 s). stdout con exit 0 se inyecta como
contexto, igual que el echo original.

Para activarlo, en settings.json -> hooks.UserPromptSubmit.hooks[0].command:
  python "C:/Users/mixtli.fonseca/.claude/hooks/knowledge_first.py"
"""
import sys, json, os

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    d = os.path.abspath(data.get("cwd") or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            print("[NEXUS] Regla Knowledge-First activa. Si no corriste /nexus en esta "
                  "sesion: correlo antes de cualquier Edit/Write de codigo del proyecto.")
            break
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    sys.exit(0)

main()
