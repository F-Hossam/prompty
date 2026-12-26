load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("DEFAULT_MODEL")
reasoning = os.getenv("DEFAULT_REASONING")

client = OpenAI(api_key=api_key)