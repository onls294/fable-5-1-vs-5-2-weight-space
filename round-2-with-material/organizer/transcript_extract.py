"""Turns a Claude Code transcript (session .jsonl or stream-json output) into a readable Markdown extract.

Removes personal paths and trims long tool outputs. Usage: python transcript_extract.py <input.jsonl> <output.md> <title>
"""
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
NAME = os.path.basename(HOME)
PATHS = [re.escape(HOME.replace("\\", "\\\\")), re.escape(HOME), re.escape(HOME.replace("\\", "/")),
         "/c/Users/" + re.escape(NAME), re.escape(NAME), r"C:[\\/]Users[\\/][A-Z0-9]{1,6}~[0-9]"]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def clean(s):
    for p in PATHS:
        s = re.sub(p, "~", s, flags=re.I)
    return EMAIL.sub(lambda m: m.group(0) if "noreply" in m.group(0) else "<email>", s)


def short(s, n):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"\n… [{len(s) - n} more characters]"


def main(src, dst, title):
    out = [f"# {title}\n", "Transcript extract: the model's text in full, tool calls, and trimmed tool outputs. "
           "Times in UTC (Bogotá = UTC-5). Personal paths replaced by `~`. The models worked in Spanish, the "
           "language of the challenge SPEC; their text is kept as written.\n"]
    n_tool = 0
    for line in open(src, encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = d.get("type")
        if t == "result":
            out.append(f"\n---\n**End:** {d.get('subtype')} · turns {d.get('num_turns')} · "
                       f"API-equivalent cost USD {d.get('total_cost_usd')} · duration {d.get('duration_ms')} ms\n")
            continue
        if t not in ("user", "assistant"):
            continue
        time = (d.get("timestamp") or "")[11:19]
        content = d.get("message", {}).get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for b in content or []:
            if not isinstance(b, dict):
                continue
            bt = b.get("type")
            if bt == "text" and b.get("text", "").strip():
                who = "Model" if t == "assistant" else "Human"
                out.append(f"\n**{who}** {time}\n\n{b['text'].strip()}\n")
            elif bt == "tool_use":
                n_tool += 1
                inp = b.get("input", {})
                body = inp.get("command") or inp.get("file_path") or inp
                out.append(f"\n`#{n_tool} {b.get('name')}` {time}\n```\n{short(body, 700)}\n```\n")
            elif bt == "tool_result":
                c = b.get("content")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
                out.append(f"<details><summary>output</summary>\n\n```\n{short(c or '', 500)}\n```\n</details>\n")
    text = clean("".join(out))
    open(dst, "w", encoding="utf-8").write(text)
    print(f"{dst}: {n_tool} tool calls, {len(text)} characters")


if __name__ == "__main__":
    main(*sys.argv[1:4])
