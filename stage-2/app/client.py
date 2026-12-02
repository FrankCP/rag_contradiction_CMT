import json
import os
from pathlib import Path

import requests
import streamlit as st

SERVER = os.getenv("API_URL", "http://localhost:8000")
DEMO = Path(__file__).resolve().parent.parent / "eval" / "demo_questions.json"
EXAMPLES = [q["question"] for q in json.loads(DEMO.read_text(encoding="utf-8"))] if DEMO.exists() else []

st.set_page_config(page_title="Contradiction-aware RAG", layout="centered")
st.title("Contradiction-aware RAG v0.1")

pick = st.selectbox("Demo question", [""] + EXAMPLES) if EXAMPLES else ""
query = st.text_input("Question", value=pick)

if query:
    with st.spinner("Searching, checking for conflicts, answering..."):
        try:
            r = requests.post(f"{SERVER}/ask", json={"query": query}, timeout=600).json()
        except requests.RequestException as e:
            st.error(f"Server not reachable: {e}")
            st.stop()
    st.subheader("Answer")
    st.write(r["answer"])
    real = [c for c in r["conflicts"] if c.get("hint", "conflict") == "conflict"]
    other = [c for c in r["conflicts"] if c.get("hint", "conflict") != "conflict"]
    st.subheader(f"Conflicts found: {len(real)}")
    for c in real:
        st.warning(f"**{c['a']['title']}**: {c['a']['text']}\n\n**{c['b']['title']}**: {c['b']['text']}\n\n"
                   f"P(contradiction) = {c['p_contradiction']}")
    if other:
        st.subheader(f"Other differences: {len(other)}")
        for c in other:
            st.info(f"{c['hint']} ({c.get('attribute', '')})\n\n**{c['a']['title']}**: {c['a']['text']}\n\n"
                    f"**{c['b']['title']}**: {c['b']['text']}")
    with st.expander("Sources"):
        for i, s in enumerate(r["sources"], 1):
            st.markdown(f"**[{i}] {s['title']}** ({s['date']}) [link]({s['url']})\n\n{s['text']}")
    st.caption(f"Latency (s): {r['latency_sec']}")
