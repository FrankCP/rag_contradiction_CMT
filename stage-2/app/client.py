import requests
import streamlit as st

SERVER = "http://localhost:8000"
EXAMPLES = ["How many World Cup goals has Messi scored?", "How many administrative okrugs does Moscow have?",
            "How many lines does the Moscow Metro have?", "When did Messi join Inter Miami?"]

st.set_page_config(page_title="Contradiction-aware RAG", layout="centered")
st.title("Contradiction-aware RAG v0.1")

query = st.text_input("Question", value=st.session_state.get("query", ""))
cols = st.columns(len(EXAMPLES))
for col, ex in zip(cols, EXAMPLES):
    if col.button(ex, use_container_width=True):
        query = ex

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