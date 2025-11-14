import ollama

try:
    ollama.pull("qwen2:1.5b")
    print("Model downloaded successfully.")
except Exception as e:
    print(f"An error occurred: {e}")
