import requests
import streamlit as st

API_URL = st.sidebar.text_input("API URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="OpsCopilot", page_icon="📊", layout="wide")
st.title("OpsCopilot")
st.caption("Customer operations intelligence · Demo environment")

try:
    overview = requests.get(f"{API_URL}/analytics/overview", timeout=5).json()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total tickets", overview["total_tickets"])
    c2.metric("Open tickets", overview["open_tickets"])
    c3.metric("Categories", len(overview["by_category"]))
    left, right = st.columns(2)
    with left:
        st.subheader("Tickets by category")
        st.bar_chart(overview["by_category"])
    with right:
        st.subheader("Tickets by priority")
        st.bar_chart(overview["by_priority"])
except requests.RequestException:
    st.warning("API not reachable. Start it with: uvicorn app.main:app --reload")

st.divider()
ask_tab, classify_tab, ingest_tab = st.tabs(["Ask the knowledge base", "Classify a ticket", "Import data"])
with ask_tab:
    question = st.text_input("Ask a question about a procedure")
    if st.button("Search and answer", disabled=len(question.strip()) < 5):
        try:
            result = requests.post(f"{API_URL}/ask", json={"question": question}, timeout=20).json()
            st.write(result["answer"])
            if result["grounded"]:
                st.subheader("Evidence")
                for item in result["evidence"]:
                    with st.expander(f"{item['source']} · score {item['score']}"):
                        st.write(item["excerpt"])
            else:
                st.info("No sufficiently relevant source was found.")
        except requests.RequestException as exc:
            st.error(f"API request failed: {exc}")
with classify_tab:
    ticket = st.text_area("Customer message", placeholder="My parcel arrived damaged...")
    if st.button("Classify", disabled=len(ticket.strip()) < 3):
        try:
            result = requests.post(f"{API_URL}/tickets/classify", json={"text": ticket}, timeout=10).json()
            st.json(result)
        except requests.RequestException as exc:
            st.error(f"API request failed: {exc}")
with ingest_tab:
    doc = st.file_uploader("Add a TXT or Markdown knowledge document", type=["txt", "md"])
    if doc and st.button("Import document"):
        result = requests.post(f"{API_URL}/ingest/document", files={"file": (doc.name, doc.getvalue())}, timeout=20)
        st.write(result.json() if result.ok else result.text)
    csv = st.file_uploader("Add a CSV ticket export", type=["csv"])
    if csv and st.button("Import tickets"):
        result = requests.post(f"{API_URL}/ingest/tickets", files={"file": (csv.name, csv.getvalue())}, timeout=20)
        st.write(result.json() if result.ok else result.text)
