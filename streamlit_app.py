import streamlit as st
import ollama
import json
import os

# --- Configuration ---
HISTORY_FILE = "chat_history.json"

st.title("Ollama LLM Interaction Engine")

# --- Utility Functions for Chat History ---
def load_chat_history():
    """Loads chat history from a JSON file."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            # If file is empty or corrupted, start fresh
            return []
    return []

def save_chat_history(messages):
    """Saves chat history to a JSON file."""
    with open(HISTORY_FILE, "w") as f:
        json.dump(messages, f, indent=4)

def list_models():
    """Returns a list of available Ollama models."""
    try:
        models_data = ollama.list()
        return [model['model'] for model in models_data['models']]
    except Exception as e:
        st.error(f"Error listing models: {e}")
        return []

# --- Sidebar for Model Management ---
st.sidebar.title("Model Management")

# Model Selection
available_models = list_models()
if 'selected_model' not in st.session_state:
    st.session_state.selected_model = available_models[0] if available_models else None

st.session_state.selected_model = st.sidebar.selectbox(
    "Select a model",
    available_models,
    index=available_models.index(st.session_state.selected_model) if st.session_state.selected_model in available_models else 0
)

# Download Model
st.sidebar.header("Download a Model")
model_to_download = st.sidebar.text_input("Enter model name to download (e.g., 'gemma:2b')")
if st.sidebar.button("Download"):
    if model_to_download:
        try:
            with st.spinner(f"Downloading {model_to_download}..."):
                ollama.pull(model_to_download)
            st.sidebar.success(f"Successfully downloaded {model_to_download}")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"Failed to download model: {e}")
    else:
        st.sidebar.warning("Please enter a model name.")

# Delete Model
st.sidebar.header("Delete a Model")
model_to_delete = st.sidebar.selectbox("Select a model to delete", [""] + available_models)
if st.sidebar.button("Delete"):
    if model_to_delete:
        try:
            ollama.delete(model_to_delete)
            st.sidebar.success(f"Successfully deleted {model_to_delete}")
            # If the deleted model was the selected one, reset it
            if st.session_state.selected_model == model_to_delete:
                st.session_state.selected_model = None
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"Failed to delete model: {e}")
    else:
        st.sidebar.warning("Please select a model to delete.")


# --- Main Application with Tabs ---
tab1, tab2 = st.tabs(["Chat", "Sentiment Analysis"])

with tab1:
    st.header(f"Chat with: `{st.session_state.selected_model}`")

    # Initialize or load chat history
    if "messages" not in st.session_state:
        st.session_state.messages = load_chat_history()

    # Display chat messages from history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Accept user input
    if prompt := st.chat_input("What is up?"):
        if not st.session_state.selected_model:
            st.warning("Please select a model from the sidebar first.")
        else:
            # Add user message to chat history and display it
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # Display assistant response and save history
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Thinking..."):
                        stream = ollama.chat(
                            model=st.session_state.selected_model,
                            messages=[
                                {"role": m["role"], "content": m["content"]}
                                for m in st.session_state.messages
                            ],
                            stream=True,
                        )
                        response = st.write_stream(stream)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    save_chat_history(st.session_state.messages)  # Save after getting a response
                except Exception as e:
                    st.error(f"An error occurred: {e}")

    # Add a button to clear chat history
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        save_chat_history([])
        st.rerun()

with tab2:
    st.header("Sentiment Analysis")
    st.write("Analyze the sentiment of a piece of text using a dedicated prompt.")

    sentiment_text = st.text_area("Enter text for sentiment analysis:", height=150)

    if st.button("Analyze Sentiment"):
        if sentiment_text:
            try:
                with st.spinner("Analyzing..."):
                    # The prompt is specifically crafted for sentiment analysis
                    prompt = f"Score the sentiment of the text below, given you response in the format of 'The sentiment is (Sentiment which is either negative or positive or neutral)'. The text is: '{sentiment_text}'"

                    # Using a model suitable for the task, as in sentiment_anal.py
                    sentiment_response = ollama.generate(
                        model="qwen2:1.5b",  # Using the model from the original script
                        prompt=prompt
                    )
                    st.success("Analysis Complete!")
                    st.write("Sentiment:")
                    st.write(sentiment_response["response"])
            except Exception as e:
                # Handle case where the model is not available
                if "model 'qwen2:1.5b' not found" in str(e):
                    st.error("The sentiment analysis model 'qwen2:1.5b' is not available. Please download it using the model management sidebar.")
                else:
                    st.error(f"An error occurred during sentiment analysis: {e}")
        else:
            st.warning("Please enter some text to analyze.")
