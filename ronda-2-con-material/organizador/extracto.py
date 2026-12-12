"""Convierte un historial de Claude Code (.jsonl de sesión o salida stream-json) en un extracto legible en Markdown.

Quita rutas personales y corta las salidas largas. Uso: python extracto.py <entrada.jsonl> <salida.md> <titulo>
"""
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
NOMBRE = os.path.basename(HOME)
RUTAS = [re.escape(HOME.replace("\\", "\\\\")), re.escape(HOME), re.escape(HOME.replace("\\", "/")),
         "/c/Users/" + re.escape(NOMBRE), re.escape(NOMBRE), r"C:[\\/]Users[\\/][A-Z0-9]{1,6}~[0-9]"]
CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def limpiar(s):
    for r in RUTAS:
        s = re.sub(r, "~", s, flags=re.I)
    s = CORREO.sub(lambda m: m.group(0) if "noreply" in m.group(0) else "<correo>", s)
    return s


def corto(s, n):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"\n… [{len(s) - n} caracteres más]"


def main(entrada, salida, titulo):
    out = [f"# {titulo}\n", "Extracto del historial: texto del modelo completo, llamadas de herramienta y salidas "
           "recortadas. Horas en UTC (Bogotá = UTC-5). Rutas personales reemplazadas por `~`.\n"]
    n_tool = 0
    for linea in open(entrada, encoding="utf-8"):
        try:
            d = json.loads(linea)
        except json.JSONDecodeError:
            continue
        t = d.get("type")
        if t == "result":
            out.append(f"\n---\n**Fin:** {d.get('subtype')} · turnos {d.get('num_turns')} · "
                       f"costo equivalente USD {d.get('total_cost_usd')} · duración {d.get('duration_ms')} ms\n")
            continue
        if t not in ("user", "assistant"):
            continue
        hora = (d.get("timestamp") or "")[11:19]
        contenido = d.get("message", {}).get("content")
        if isinstance(contenido, str):
            contenido = [{"type": "text", "text": contenido}]
        for b in contenido or []:
            bt = b.get("type")
            if bt == "text" and b.get("text", "").strip():
                quien = "Modelo" if t == "assistant" else "Persona"
                out.append(f"\n**{quien}** {hora}\n\n{b['text'].strip()}\n")
            elif bt == "tool_use":
                n_tool += 1
                inp = b.get("input", {})
                cuerpo = inp.get("command") or inp.get("file_path") or inp
                out.append(f"\n`#{n_tool} {b.get('name')}` {hora}\n```\n{corto(cuerpo, 700)}\n```\n")
            elif bt == "tool_result":
                c = b.get("content")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
                out.append(f"<details><summary>salida</summary>\n\n```\n{corto(c or '', 500)}\n```\n</details>\n")
    texto = limpiar("".join(out))
    open(salida, "w", encoding="utf-8").write(texto)
    print(f"{salida}: {n_tool} llamadas de herramienta, {len(texto)} caracteres")


if __name__ == "__main__":
    main(*sys.argv[1:4])
