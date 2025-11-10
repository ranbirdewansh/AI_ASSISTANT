import streamlit as st
try:
    import google.genai as genai
    GENAI_AVAILABLE = True
except ModuleNotFoundError:
    genai = None
    GENAI_AVAILABLE = False
    # Show a warning in the Streamlit UI when the app loads
    try:
        st.warning(
            "Optional package 'google-genai' is not installed — AI features are disabled.\n"
            "To enable, run: python -m pip install google-genai and restart the app."
        )
    except Exception:
        pass
import os
import json
import tempfile
from datetime import datetime
from typing import Optional
import dateparser
import re

# -------------------------
# Page Config
# -------------------------
st.set_page_config(page_title="AI Smart Assistant", layout="centered")
st.title("🤖 AI Smart Personal Assistant")

# -------------------------
# Load API Key from Streamlit Secrets
# -------------------------
try:
    GEMINI_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    st.error("GEMINI_API_KEY not found in .streamlit/secrets.toml. Add it and restart.")
    st.stop()

# -------------------------
# Gemini client
# -------------------------
if GENAI_AVAILABLE:
    try:
        client = genai.Client(api_key=GEMINI_KEY)
    except Exception:
        client = None
else:
    client = None

# -------------------------
# Reminders Persistence
# -------------------------
REMINDERS_FILE = os.path.abspath("reminders.json")

def load_reminders():
    if not os.path.exists(REMINDERS_FILE):
        return []
    try:
        with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure we have a list of reminders
            if isinstance(data, list):
                # Validate minimal shape
                valid = []
                for item in data:
                    if isinstance(item, dict) and "time" in item and "text" in item:
                        valid.append(item)
                return valid
            return []
    except Exception:
        return []

def save_reminders(reminders):
    # Write atomically to avoid partial files and improve reliability
    dirpath = os.path.dirname(REMINDERS_FILE) or os.getcwd()
    try:
        os.makedirs(dirpath, exist_ok=True)
    except Exception:
        # ignore mkdir errors; we'll surface write errors below
        pass

    try:
        # Use a temp file in the same directory then replace
        with tempfile.NamedTemporaryFile("w", delete=False, dir=dirpath, encoding="utf-8") as tf:
            json.dump(reminders, tf, ensure_ascii=False, indent=2)
            tempname = tf.name
        os.replace(tempname, REMINDERS_FILE)
    except Exception as e:
        # Surface the error in the Streamlit UI so it's visible when running the app
        try:
            st.error(f"Failed to write reminders file '{REMINDERS_FILE}': {e}")
        except Exception:
            # If st is not available for some reason, fallback to printing
            print(f"Failed to write reminders file '{REMINDERS_FILE}': {e}")
        # Clean up temp file if present
        try:
            if 'tempname' in locals() and os.path.exists(tempname):
                os.remove(tempname)
        except Exception:
            pass
        raise

def add_reminder(dt: datetime, text: str):
    # Normalize
    if not isinstance(dt, datetime):
        raise TypeError("dt must be a datetime.datetime")
    text = (text or "").strip()
    if not text:
        text = "(no text)"

    reminders = load_reminders()
    new_item = {"time": dt.isoformat(), "text": text}

    # Avoid exact duplicates
    for r in reminders:
        if r.get("time") == new_item["time"] and r.get("text") == new_item["text"]:
            # already saved
            try:
                st.info("Reminder already exists — not saving duplicate.")
            except Exception:
                pass
            return

    reminders.append(new_item)
    save_reminders(reminders)

def remove_reminder(index: int):
    reminders = load_reminders()
    if 0 <= index < len(reminders):
        reminders.pop(index)
        save_reminders(reminders)

def get_pending_reminders():
    reminders = load_reminders()
    pending = []
    for r in reminders:
        try:
            # Prefer ISO parsing for stored times
            try:
                t = datetime.fromisoformat(r["time"])
            except Exception:
                t = dateparser.parse(r["time"]) if r.get("time") else None
            if t:
                pending.append({"time": t, "text": r["text"], "raw": r})
        except Exception:
            pass
    # sort by time
    pending.sort(key=lambda x: x["time"] or datetime.max)
    return pending

def parse_reminder_command(text: str):
    lower = text.lower()

    # Common patterns: "remind me tomorrow at 5", "remind me in 30 minutes"
    if "remind me" in lower or "set reminder" in lower:
        dt = dateparser.parse(
            text,
            settings={
                "PREFER_DATES_FROM": "future",
                "RELATIVE_BASE": datetime.now()
            }
        )
        if dt:
            # Extract action (what to remind) preserving original casing
            if " to " in lower:
                idx = lower.find(" to ")
                action = text[idx + 4 :].strip()
            else:
                # fallback — remove the command prefix
                action = re.sub(r"(?i)remind me|set reminder", "", text).strip()
            return dt, action

    # Natural: "in 10 minutes", "in 2 hours"
    if lower.startswith("in "):
        dt = dateparser.parse(
            text,
            settings={
                "PREFER_DATES_FROM": "future",
                "RELATIVE_BASE": datetime.now()
            }
        )
        if dt:
            # Try to extract action after the time phrase like "in 10 minutes to check the oven"
            lower_text = text.lower()
            pos = lower_text.find(" to ")
            if pos != -1:
                action = text[pos + 4 :].strip()
            else:
                action = text
            return dt, action

    return None, None


def save_reminder_from_text(text: str, base_dt: Optional[datetime] = None) -> Optional[dict]:
    """Try to parse a datetime and action from arbitrary text and save a reminder.
    Returns the saved reminder dict on success, or None on failure.
    """
    if base_dt is None:
        base_dt = datetime.now()

    # First, try to parse the direct user-style command
    try:
        dt, action = parse_reminder_command(text)
        if dt:
            add_reminder(dt, action)
            return {"time": dt, "text": action}
    except Exception:
        pass

    # Next, search for dates inside the text (useful for assistant replies)
    try:
        sd = dateparser.search.search_dates(
            text,
            settings={
                "PREFER_DATES_FROM": "future",
                "RELATIVE_BASE": base_dt
            }
        )
        if sd:
            # choose the first plausible future candidate
            dt_candidate = None
            matched_text = None
            for mt, cand in sd:
                if cand and cand > datetime.now():
                    dt_candidate = cand
                    matched_text = mt
                    break
            if not dt_candidate:
                matched_text, dt_candidate = sd[0]

            # Extract action: look before the matched_text for a 'to <action>' phrase
            action = None
            try:
                start = text.lower().find(matched_text.lower())
                before = text[:start]
                m = re.search(r"\bto\s+([^.,;]+)$", before, re.IGNORECASE)
                if m:
                    action = m.group(1).strip()
                else:
                    # look after the matched_text
                    after = text[start + len(matched_text) :]
                    m2 = re.search(r"\bto\s+([^.,;]+)", after, re.IGNORECASE)
                    if m2:
                        action = m2.group(1).strip()
            except Exception:
                action = None

            if not action:
                action = text

            add_reminder(dt_candidate, action)
            return {"time": dt_candidate, "text": action}
    except Exception:
        pass

    return None

# -------------------------
# Process Input Callback
# -------------------------
# -------------------------
# Session State
# -------------------------
if "history" not in st.session_state:
    st.session_state.history = []

if "input_widget" not in st.session_state:
    st.session_state.input_widget = ""

def process_input():
    user_input = st.session_state.input_widget
    if not user_input.strip():
        return

    # First, attempt to directly save a reminder from the user's text
    saved = None
    try:
        saved = save_reminder_from_text(user_input)
    except Exception as e:
        try:
            st.error(f"Error saving reminder from input: {e}")
        except Exception:
            pass

    if saved:
        t = saved["time"]
        txt = saved["text"]
        assistant_reply = f"✅ Reminder saved for {t.strftime('%Y-%m-%d %H:%M')} — '{txt}'"
        try:
            st.success(f"Saved reminder to {REMINDERS_FILE}")
        except Exception:
            pass
    else:
        current_dt = datetime.now().strftime("%A, %d %B %Y %I:%M %p")
        prompt = (
            f"You are a helpful personal assistant. The current date/time is {current_dt}.\n"
            f"Answer the user's question concisely. If the user asks to set reminders, interpret times flexibly.\n\n"
            f"User: {user_input}\nAssistant:"
        )
        try:
            response = client.models.generate_content(
                model="models/gemini-2.5-flash",
                contents=prompt
            )
            assistant_reply = response.text
        except Exception as e:
            assistant_reply = f"❌ Gemini API Error: {e}"

        # Try to save a reminder from the assistant's reply
        try:
            saved2 = save_reminder_from_text(assistant_reply)
            if saved2:
                t = saved2["time"]
                txt = saved2["text"]
                assistant_reply += f"\n\n✅ Reminder saved for {t.strftime('%Y-%m-%d %H:%M')} — '{txt}'"
                try:
                    st.success(f"Saved reminder to {REMINDERS_FILE}")
                except Exception:
                    pass
            else:
                # show debug info to help diagnose parse failures
                try:
                    sd = dateparser.search.search_dates(
                        assistant_reply,
                        settings={
                            "PREFER_DATES_FROM": "future",
                            "RELATIVE_BASE": datetime.now()
                        }
                    )
                    st.write("search_dates result (debug):", sd)
                    st.write("---")
                    st.write("Assistant reply (debug):")
                    st.write(assistant_reply)
                except Exception:
                    pass
        except Exception:
            pass

    st.session_state.history.append({"role": "user", "text": user_input})
    st.session_state.history.append({"role": "assistant", "text": assistant_reply})
    st.session_state.input_widget = ""  # Safe to reset here after callback

# -------------------------
# Input Widget
# -------------------------
st.text_input("Type a command or question:", key="input_widget", on_change=process_input)

# -------------------------
# Clear History Button
# -------------------------
if st.button("Clear History"):
    st.session_state.history = []
    st.success("Chat history cleared.")

# -------------------------
# Display Conversation
# -------------------------
st.markdown("### Conversation")
for item in st.session_state.history[::-1]:
    if item["role"] == "user":
        st.markdown(f"**You:** {item['text']}")
    else:
        st.markdown(f"**Assistant:** {item['text']}")
    st.write("---")

# -------------------------
# Display Saved Reminders
# -------------------------
st.markdown("### Reminders (saved)")
reminders = load_reminders()
if not reminders:
    st.info("No saved reminders.")
else:
    for i, r in enumerate(reminders):
        try:
            when = dateparser.parse(r["time"])
            when_str = when.strftime("%Y-%m-%d %H:%M") if when else r["time"]
        except Exception:
            when_str = r["time"]
        st.write(f"- **{when_str}** — {r['text']}")
        if st.button("Delete", key=f"del_{i}"):
            remove_reminder(i)
            st.experimental_rerun()

# -------------------------
# Tips & Examples
# -------------------------
st.markdown("---")
st.markdown("### Tips & Examples")
st.write("""
- Try: **Remind me tomorrow at 9am to call mom**  
- Try: **Remind me in 10 minutes to check the oven**  
- Ask: **What is today's date?**  
- Ask: **Explain linear regression in simple words**  
""")
