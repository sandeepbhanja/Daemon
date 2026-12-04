import sys

from client import HuggingFaceClient

class LogProbViewer:
    
    HfClient = None
    
    def __init__(self):
        self.HfClient = HuggingFaceClient()
        pass
    
    def llm_call(self):
        if len(sys.argv) < 1:
            print("Usage: python logprob_viewer.py <input_text>")
            sys.exit(1)
        input = sys.argv[1]
        self.HfClient.hf_inference(input)
        
viewer = LogProbViewer()
viewer.llm_call()   