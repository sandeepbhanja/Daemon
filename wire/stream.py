from dataclasses import dataclass

from wire.events import TextDelta,ReasoningDelta,Finish,Usage,Done,parse_payload

@dataclass
class StreamResult:
    text:str
    reasoning: str
    finish_reason: str | None
    usage: object
    completed: bool

class StreamAccumulator:
    def __init__(self):
        self.text = ""
        self.reasoning = ""
        self.finish_reason = None
        self.usage = None
        self.completed = False
        
    def add(self,events):
        for event in events:
            if isinstance(event,TextDelta):
                self.text = self.text + event.text
            if isinstance(event,ReasoningDelta):
                self.reasoning = self.reasoning + event.text
            if isinstance(event,Finish):
                if self.finish_reason is None and event.reason:
                    self.finish_reason = event.reason
            if isinstance(event,Usage):
                self.usage = event
            if isinstance(event,Done):
                self.completed = True
            
    def result(self):
        return StreamResult(self.text,self.reasoning,self.finish_reason,self.usage,self.completed)

def iter_sse_data(lines):
    payload = ""
    for line in lines:
        if len(line.strip())==0:
            if len(payload) > 0:
                yield payload
            payload = ""
            continue
        if line.strip().startswith(':'):
            continue
        if line.strip().startswith('data:'):
            payload = line.strip()[5:].lstrip()
            
def accumulate(lines):
    stream_accumulator = StreamAccumulator()
    for payload in iter_sse_data(lines):
        events = parse_payload(payload)
        stream_accumulator.add(events)
    
    return stream_accumulator.result()