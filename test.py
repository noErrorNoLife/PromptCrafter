import fastapi_poe as fp

message = fp.ProtocolMessage(role="user", content="Hello world")

api_key = "ZrDM8Qe9Ed3rGO7jrHUoeKVNZdvQ1O9OO7LKs5yRIuY"  # or os.getenv("POE_API_KEY")

for partial in fp.get_bot_response_sync(
    messages=[message], bot_name="GPT-4o-mini", api_key=api_key
):
    print(partial.text)