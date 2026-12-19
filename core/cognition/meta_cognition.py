from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import re
from langchain.prompts import PromptTemplate
# Remove LLMChain import since we use invoke directly
from langchain.llms.base import BaseLLM

@dataclass
class CognitiveProcess:
    """Represents a single cognitive process/decision"""
    timestamp: datetime
    process_type: str  # "decision", "reasoning", "learning", etc.
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    reasoning_chain: List[str]  # Step-by-step reasoning
    confidence: float
    success_metrics: Dict[str, float] = field(default_factory=dict)
    meta_reflection: Optional[str] = None

@dataclass
class MetaCognitiveInsight:
    """Represents insights about cognitive processes"""
    insight_type: str  # "bias_detected", "strategy_improvement", "error_pattern", etc.
    description: str
    confidence: float
    suggested_improvement: str
    created_at: datetime = field(default_factory=datetime.now)

def _parse_json_object(text: str) -> Dict[str, Any]:
    """The JSON object in an LLM reply, also when it is wrapped in other text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        raise ValueError("Could not parse JSON from response")


def _shorten(text: str, limit: int) -> str:
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    head = text[: limit - 1]
    cut = head.rfind(" ")
    return (head[:cut] if cut > 0 else head).rstrip() + "…"


class MetaCognitiveSystem:
    # Pattern analysis reads the last 10 processes and strategies the last 5
    # insights: twice that is kept, and nothing older.
    MAX_HISTORY = 20
    # What her next decision is told about her own thinking: one short note.
    REFLECTION_LIMIT = 240

    def __init__(self, llm: BaseLLM):
        self.llm = llm
        self.cognitive_history: List[CognitiveProcess] = []
        self.insights: List[MetaCognitiveInsight] = []
        # The latest note to herself about how she thought, for the next decision.
        self.last_reflection: str = ""
        self.cognitive_biases: Dict[str, float] = {
            "confirmation_bias": 0.0,
            "anchoring_bias": 0.0,
            "availability_bias": 0.0,
            "overconfidence": 0.0
        }
        self.thinking_strategies: Dict[str, Dict[str, Any]] = {}
    
    def monitor_cognitive_process(self, process_type: str, input_data: Dict, 
                                output_data: Dict, reasoning_chain: List[str], 
                                confidence: float) -> CognitiveProcess:
        """Monitor and record a cognitive process"""
        process = CognitiveProcess(
            timestamp=datetime.now(),
            process_type=process_type,
            input_data=input_data,
            output_data=output_data,
            reasoning_chain=reasoning_chain,
            confidence=confidence
        )
        
        self.cognitive_history.append(process)
        del self.cognitive_history[:-self.MAX_HISTORY]
        return process

    def restore_reflection(self, text: Any) -> None:
        """Take back the note a saved state kept; anything but text is ignored."""
        if isinstance(text, str):
            self.last_reflection = _shorten(text, self.REFLECTION_LIMIT)

    def format_reflection_for_prompt(self) -> str:
        return self.last_reflection or "Nothing noted yet."

    def _record_reflection(self, reflection_data: Dict[str, Any]) -> MetaCognitiveInsight:
        """Keep an insight, count the biases it names and update her note to herself."""
        insight = MetaCognitiveInsight(
            insight_type=reflection_data["insight_type"],
            description=reflection_data["description"],
            confidence=reflection_data["confidence"],
            suggested_improvement=reflection_data["suggested_improvement"]
        )
        self.insights.append(insight)
        del self.insights[:-self.MAX_HISTORY]

        if "bias_detected" in reflection_data:
            bias_detected = reflection_data["bias_detected"]
            # Handle both single string and list of biases
            if isinstance(bias_detected, list):
                for bias_type in bias_detected:
                    if isinstance(bias_type, str) and bias_type in self.cognitive_biases:
                        self.cognitive_biases[bias_type] += 0.1
            elif isinstance(bias_detected, str) and bias_detected in self.cognitive_biases:
                self.cognitive_biases[bias_detected] += 0.1

        note = reflection_data.get("note_to_self") or insight.suggested_improvement
        if isinstance(note, str) and note.strip():
            self.last_reflection = _shorten(note, self.REFLECTION_LIMIT)
        return insight

    def reflect_and_suggest(self, process: CognitiveProcess,
                            current_situation: Dict[str, Any]) -> tuple[Optional[MetaCognitiveInsight], Dict[str, Any]]:
        """Reflect on a process and suggest strategies in one LLM call.

        Returns the insight (``None`` when the reply was unusable) and the
        strategies dict (with an ``error`` key when it failed), like
        ``reflect_on_process`` and ``suggest_thinking_strategy`` together.
        """
        prompt = PromptTemplate(
            input_variables=["process_type", "input_data", "output_data", "reasoning_chain",
                             "confidence", "current_situation", "cognitive_biases", "insights"],
            template="""Analyze this cognitive process, identify potential issues or improvements, and suggest thinking strategies for the next one.

Process Type: {process_type}
Input Data: {input_data}
Output Data: {output_data}
Reasoning Chain: {reasoning_chain}
Confidence: {confidence}

Current Situation: {current_situation}
Known Cognitive Biases: {cognitive_biases}
Recent Insights: {insights}

Think through this step by step:
1. Was the reasoning logical and complete?
2. Were there any cognitive biases present?
3. Was the confidence level appropriate?
4. What strategies would make the next decision better?

Respond in JSON format:
{{
    "insight_type": "bias_detected|strategy_improvement|error_pattern|good_reasoning",
    "description": "detailed analysis of the cognitive process",
    "confidence": 0.8,
    "suggested_improvement": "specific suggestion for improvement",
    "bias_detected": "type of bias if any",
    "reasoning_quality": "excellent|good|fair|poor",
    "strategies": ["strategy1", "strategy2"],
    "bias_mitigation": "how to avoid biases",
    "reasoning_approach": "suggested reasoning method",
    "confidence_calibration": "how to assess confidence",
    "note_to_self": "one short first-person sentence on what to do differently next time"
}}"""
        )
        output_data = process.output_data
        if isinstance(output_data, dict):
            # The trace is already the reasoning chain below.
            output_data = {k: v for k, v in output_data.items() if k != "reasoning_trace"}
        insights_text = "\n".join(
            f"- {insight.insight_type}: {insight.description}" for insight in self.insights[-5:]
        )
        try:
            response = self.llm.invoke(prompt.format(
                process_type=process.process_type,
                input_data=json.dumps(process.input_data, default=str),
                output_data=json.dumps(output_data, default=str),
                reasoning_chain="\n".join(str(item) for item in process.reasoning_chain),
                confidence=process.confidence,
                current_situation=json.dumps(current_situation, default=str),
                cognitive_biases=json.dumps(self.cognitive_biases),
                insights=insights_text,
            ))
            result = response.content if hasattr(response, 'content') else str(response)
            data = _parse_json_object(result)
            if not isinstance(data, dict):
                raise ValueError("Reflection is not a JSON object")
        except Exception as e:
            print(f"Error in meta-cognitive reflection: {e}")
            return None, {"error": f"Reflection failed: {e}"}

        try:
            insight = self._record_reflection(data)
        except Exception as e:
            print(f"Error in meta-cognitive reflection: {e}")
            insight = None
        strategies = {
            key: data[key]
            for key in ("strategies", "bias_mitigation", "reasoning_approach", "confidence_calibration")
            if key in data
        }
        return insight, strategies
    
    def reflect_on_process(self, process: CognitiveProcess) -> MetaCognitiveInsight:
        """Reflect on the quality of a cognitive process"""
        reflection_prompt = PromptTemplate(
            input_variables=["process_type", "input_data", "output_data", "reasoning_chain", "confidence"],
            template="""Analyze this cognitive process and identify potential issues or improvements:

Process Type: {process_type}
Input Data: {input_data}
Output Data: {output_data}
Reasoning Chain: {reasoning_chain}
Confidence: {confidence}

Think through this step by step:
1. Was the reasoning logical and complete?
2. Were there any cognitive biases present?
3. Was the confidence level appropriate?
4. Could the reasoning have been improved?
5. What strategies would make this process better?

Respond in JSON format:
{{
    "insight_type": "bias_detected|strategy_improvement|error_pattern|good_reasoning",
    "description": "detailed analysis of the cognitive process",
    "confidence": 0.8,
    "suggested_improvement": "specific suggestion for improvement",
    "bias_detected": "type of bias if any",
    "reasoning_quality": "excellent|good|fair|poor"
}}"""
        )
        
        # Use invoke directly instead of LLMChain
        try:
            # Safely convert input_data and output_data to JSON strings
            try:
                input_data_str = json.dumps(process.input_data, default=str)
            except (TypeError, ValueError):
                input_data_str = str(process.input_data)
            
            try:
                output_data_str = json.dumps(process.output_data, default=str)
            except (TypeError, ValueError):
                output_data_str = str(process.output_data)
            
            # Safely join reasoning chain (handle nested lists)
            reasoning_chain_items = []
            for item in process.reasoning_chain:
                if isinstance(item, str):
                    reasoning_chain_items.append(item)
                else:
                    reasoning_chain_items.append(str(item))
            reasoning_chain_str = "\n".join(reasoning_chain_items)
            
            response = self.llm.invoke(
                reflection_prompt.format(
                    process_type=process.process_type,
                    input_data=input_data_str,
                    output_data=output_data_str,
                    reasoning_chain=reasoning_chain_str,
                    confidence=process.confidence
                )
            )
            result = response.content if hasattr(response, 'content') else str(response)
            
            reflection_data = _parse_json_object(result)
            return self._record_reflection(reflection_data)
            
        except Exception as e:
            print(f"Error in meta-cognitive reflection: {e}")
            return None
    
    def analyze_cognitive_patterns(self) -> Dict[str, Any]:
        """Analyze patterns across multiple cognitive processes"""
        if len(self.cognitive_history) < 3:
            return {"message": "Not enough data for pattern analysis"}
        
        pattern_prompt = PromptTemplate(
            input_variables=["cognitive_history"],
            template="""Analyze these cognitive processes and identify patterns:

Cognitive History:
{cognitive_history}

Look for:
1. Recurring biases or errors
2. Successful reasoning patterns
3. Areas where confidence is often misplaced
4. Strategies that work well
5. Opportunities for improvement

Respond in JSON format:
{{
    "recurring_biases": ["bias1", "bias2"],
    "successful_patterns": ["pattern1", "pattern2"],
    "confidence_issues": "description of confidence problems",
    "improvement_areas": ["area1", "area2"],
    "overall_cognitive_health": "excellent|good|fair|poor"
}}"""
        )
        
        # Format cognitive history for analysis
        history_text = "\n\n".join([
            f"Process {i+1}: {p.process_type} (confidence: {p.confidence})"
            for i, p in enumerate(self.cognitive_history[-10:])  # Last 10 processes
        ])
        
        try:
            # Use invoke directly instead of LLMChain
            response = self.llm.invoke(pattern_prompt.format(cognitive_history=history_text))
            result = response.content if hasattr(response, 'content') else str(response)
            return json.loads(result)
        except Exception as e:
            return {"error": f"Pattern analysis failed: {e}"}
    
    def suggest_thinking_strategy(self, current_situation: Dict) -> Dict[str, Any]:
        """Suggest thinking strategies based on meta-cognitive insights"""
        strategy_prompt = PromptTemplate(
            input_variables=["current_situation", "cognitive_biases", "insights"],
            template="""Based on meta-cognitive insights, suggest thinking strategies for this situation:

Current Situation: {current_situation}
Known Cognitive Biases: {cognitive_biases}
Recent Insights: {insights}

Suggest specific strategies to:
1. Avoid known biases
2. Improve reasoning quality
3. Calibrate confidence appropriately
4. Enhance decision-making

Respond in JSON format:
{{
    "strategies": ["strategy1", "strategy2"],
    "bias_mitigation": "how to avoid biases",
    "reasoning_approach": "suggested reasoning method",
    "confidence_calibration": "how to assess confidence"
}}"""
        )
        
        # Format insights for display
        insights_text = "\n".join([
            f"- {insight.insight_type}: {insight.description}"
            for insight in self.insights[-5:]  # Last 5 insights
        ])
        
        try:
            # Use invoke directly instead of LLMChain
            response = self.llm.invoke(
                strategy_prompt.format(
                    current_situation=json.dumps(current_situation),
                    cognitive_biases=json.dumps(self.cognitive_biases),
                    insights=insights_text
                )
            )
            result = response.content if hasattr(response, 'content') else str(response)
            return json.loads(result)
        except Exception as e:
            return {"error": f"Strategy suggestion failed: {e}"}
    
    def get_meta_cognitive_stats(self) -> Dict[str, Any]:
        """Get statistics about meta-cognitive performance"""
        return {
            "total_processes": len(self.cognitive_history),
            "total_insights": len(self.insights),
            "cognitive_biases": self.cognitive_biases,
            "recent_insights": [
                {
                    "type": insight.insight_type,
                    "description": insight.description,
                    "confidence": insight.confidence
                }
                for insight in self.insights[-3:]  # Last 3 insights
            ]
        }