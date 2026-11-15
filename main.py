"""終端機版（除錯用）：python main.py [ollama|cloud] [supermarket|classroom]。網頁版請執行 python server.py。

終端機版不讀寫玩家檔案，每次都是新的一場。
"""
import asyncio
import sys

from ai.session import Scene

DIM, RED, RESET = "\033[2m", "\033[31m", "\033[0m"


def show_status(scene: Scene):
    s = scene.state()
    obj = s["objectives"]
    print(f"\n📝 {obj['title']}")
    for i in obj["items"]:
        print(f"  {'✅' if i['done'] else '▶️' if i['active'] else '⬜'} {i['label']} {i['note']}")
    if s["wallet"] is not None:
        print(f"💵 ${s['wallet']:.2f}")
    if s["panel"]:
        rows = ", ".join(f"{r['label']} {r['value']}" for r in s["panel"]["rows"]) or s["panel"]["empty"]
        print(f"{s['panel']['title']}：{rows} {s['panel']['total']}")
    print()


def show_handout(scene: Scene):
    h = scene.state()["handout"]
    if not h:
        print("這個場景沒有講義。")
        return
    print(f"\n📄 {h['title']}")
    for sec in h["sections"]:
        print(f"\n## {sec['heading']}\n{sec['text']}")
    print()


async def main():
    provider = sys.argv[1] if len(sys.argv) > 1 else None
    scene = Scene(provider, sys.argv[2] if len(sys.argv) > 2 else "supermarket")
    npc = scene.defn.npc
    print(f"=== {scene.defn.title} ===（模型：{scene.provider.label}）")
    print("指令：/status 看目標  /handout 看講義  /quit 離開")
    show_status(scene)
    print(f"{npc}: {scene.greeting()['line']}")

    while not scene.ctx.finished:
        text = input("\nYou: ").strip()
        if not text:
            continue
        if text == "/quit":
            break
        if text in ("/status", "/list", "/cart"):
            show_status(scene); continue
        if text == "/handout":
            show_handout(scene); continue
        try:
            async for ev in scene.turn(text):
                t = ev["type"]
                if t == "tool":
                    print(f"{DIM}  [tool] {ev['name']}({ev['args']}) -> {ev['result']}{RESET}")
                elif t == "guardrail":
                    print(f"{DIM}  [guardrail:{ev['name']}] {ev['detail']}{RESET}")
                elif t == "clerk":
                    print(f"{npc} ({ev['emotion']}): {ev['line']}")
                elif t == "usage":
                    print(f"{DIM}  ({ev['tokens']} tokens, 累計 {ev['total']}){RESET}")
        except Exception as e:
            print(f"{RED}  [錯誤] {type(e).__name__}: {str(e)[:300]}{RESET}")

    print("\n評分中…")
    r = await scene.finish()
    print(f"\n========== {r['summary_line']} ==========")
    for i in r["items"]:
        print(f"{'✅' if i['ok'] else '❌'} {i['label']}（{i['note']}）")
    if r.get("extra"):
        print("🛒 清單外：" + ", ".join(r["extra"]))
    if r["score"]:
        s = r["score"]
        print(f"流暢 {s['fluency']:+d}  禮貌 {s['politeness']:+d}  正確 {s['accuracy']:+d}")
        print("新單字：" + ", ".join(s["vocab"]))
        for tip in s["tips"]:
            print(" ・" + tip)
        print(s["summary"])


if __name__ == "__main__":
    asyncio.run(main())
