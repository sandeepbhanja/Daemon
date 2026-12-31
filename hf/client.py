
import dotenv
from openai import OpenAI


class HuggingFaceClient:
    def __init__(self, api_key: str | None = None) -> None:
        
        self.api_key = api_key
        
        if api_key is None:
            self.api_key = dotenv.get_key(".env", "OPENROUTER_API_KEY")
        
        self.client = OpenAI(api_key=self.api_key, base_url="https://openrouter.ai/api/v1") 
        
    def hf_inference(self, input: str) -> None:
        """
        Perform inference using a Hugging Face model.

        Args:
            input: The prompt to send. The response is written to
                logprob_output.json.
        """
        print(f"Input: {input}")
        completion = self.client.chat.completions.create(
            model="recursive/flint-v1.0:free",
            messages=[{"role": "user", "content": input}],
            logprobs=True,
            top_logprobs=5
        )
        with open("logprob_output.json", "w",encoding="utf-8") as f:
            f.write(completion.json())


if __name__ == "__main__":
    client = HuggingFaceClient()
    client.hf_inference("Hello World")