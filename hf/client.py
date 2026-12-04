from openai import OpenAI
import dotenv

from wire import stream
class HuggingFaceClient():
    client = None
    
    def __init__(self, api_key=None, **kwargs):
        
        self.api_key = api_key
        
        if api_key is None:
            self.api_key = dotenv.get_key(".env", "OPENROUTER_API_KEY")
        
        self.client = OpenAI(api_key=self.api_key, base_url="https://openrouter.ai/api/v1") 
        
    def hf_inference(self, input, **kwargs):
        """
        Perform inference using a Hugging Face model.

        Args:
            input (dict): The input data for the model.
            **kwargs: Additional keyword arguments to pass to the request.

        Returns:
            dict: The response from the Hugging Face API.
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
            
    def http_stream(self,input):
        stream.http_call(self.api_key,input)
            
    
 
if __name__ == "__main__":
    client = HuggingFaceClient()
    client.http_stream("Hello World")