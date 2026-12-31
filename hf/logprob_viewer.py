import sys

from hf.client import HuggingFaceClient


class LogProbViewer:
    
    def __init__(self) -> None:
        self.HfClient = HuggingFaceClient()
    
    def llm_call(self) -> None:
        if len(sys.argv) < 1:
            print("Usage: python logprob_viewer.py <input_text>")
            sys.exit(1)
        input = sys.argv[1]
        self.HfClient.hf_inference(input)
        
viewer = LogProbViewer()
viewer.llm_call()   