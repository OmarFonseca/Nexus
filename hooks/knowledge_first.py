#!/usr/bin/env python3
"""UserPromptSubmit: recordatorio Knowledge-First si el cwd (o un padre) tiene .nexus/.

Reemplazo del hook bash inline (auditoria F5 #24): el `bash` del PATH en Windows puede
ser el stub de WSL (medido: fallaba tras 17 s). stdout con exit 0 se inyecta como
contexto, igual que el echo original.

Para activarlo, en settings.json -> hooks.UserPromptSubmit.hooks[0].command:
  python "<ruta-a>/.claude/hooks/knowledge_first.py"   # hooks/install/install.py lo cablea solo
"""
import sys, json, os

_ACTOR = "knowledge_first"

def _ev(root, event, outcome, **detail):
    """Evento al log del framework (track PROPIOCEPCION). Fail-safe: si falta, no-op."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        for _ in range(5):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                if cand not in sys.path:
                    sys.path.insert(0, cand)
                from evlog import log
                return log(root, actor=_ACTOR, event=event, outcome=outcome,
                           detail=detail or None)
            base = os.path.dirname(base)
    except Exception:
        pass
    return False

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
            # Abre el turno del candado de consulta (hooks/consulta_gate.py): cero consultas al
            # indice todavia; «sin indice» en el prompt deja el turno libre a proposito.
            try:
                prompt = (data.get("prompt") or "").lower()
                libre = "sin indice" in prompt or "sin índice" in prompt
                with open(os.path.join(d, ".nexus", "_turno.json"), "w", encoding="utf-8") as f:
                    json.dump({"consultas": 0, "negadas": 0, "libre": libre}, f)
            except Exception:
                pass
            # Mientras el conocimiento vaya atras del codigo (lo mide vigencia_sessionstart.py al
            # arrancar y deja este marcador), una linea por prompt: sentinel no corre solo.
            try:
                marca = os.path.join(d, ".nexus", "_vigencia.json")
                if os.path.isfile(marca):
                    with open(marca, encoding="utf-8") as f:
                        v = json.load(f)
                    print((v.get("linea") or "[NEXUS] El conocimiento va atras del codigo") +
                          " -> corre /nexus-sentinel para ponerlo al dia.")
            except Exception:
                pass
            _ev(d, "knowledge_first_reminder", "fired")
            break
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    sys.exit(0)

main()
