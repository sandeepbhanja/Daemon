import json
from dataclasses import dataclass

from wire.errors import MalformedStreamError


@dataclass
class TextDelta:
    text: str
    
@dataclass
class ReasoningDelta:
    text: str    

@dataclass
class Finish:
    reason: str
    
@dataclass
class Usage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    
@dataclass
class Done:
    pass


Event = TextDelta | ReasoningDelta | Finish | Usage | Done


def parse_payload(payload: str) -> list[Event]:
    if payload == '[DONE]':
        return [Done()]
    else:
        events: list[Event] = []
        try:
            line_json = json.loads(payload)
        except json.JSONDecodeError:
            raise MalformedStreamError("Malformed stream payload. Unable to parse JSON.")
        choices = line_json.get("choices",[])
        if(len(choices)>0):
            choices_object = choices[-1]
            text_content = choices_object.get("delta",{}).get("content","")
            finish_reason = choices_object.get("finish_reason","")
            reasoning_content = choices_object.get("delta",{}).get("reasoning","")
            if text_content:
                events.append(TextDelta(text_content))
            if reasoning_content:
                events.append(ReasoningDelta(reasoning_content))
            if finish_reason:
                events.append(Finish(finish_reason))
           
        if line_json.get("usage"):
            usage = Usage(line_json.get("usage",{}).get("prompt_tokens",0),line_json.get("usage",{}).get("completion_tokens",0),line_json.get("usage",{}).get("total_tokens",0))
            events.append(usage)
            
        return events