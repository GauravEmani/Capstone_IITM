import json

class FeedbackManager:
    def __init__(self, feedback_file="logs/feedback.log"):
        self.feedback_file = feedback_file
        self.feedback = self._load_feedback()

    def _load_feedback(self):
        try:
            with open(self.feedback_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"positive": 0, "negative": 0, "notes": []}

    def _save_feedback(self):
        with open(self.feedback_file, "w", encoding="utf-8") as f:
            json.dump(self.feedback, f)

    def add_feedback(self, rating: str, note: str = ""):
        if rating == "positive":
            self.feedback["positive"] += 1
        elif rating == "negative":
            self.feedback["negative"] += 1
        if note:
            self.feedback["notes"].append(note)
        self._save_feedback()

    def get_summary(self):
        return self.feedback

    def adjust_behavior(self):
        """
        Simple adaptation logic:
        - If negative feedback > positive, agent becomes more cautious.
        - If positive feedback dominates, agent is more confident.
        """
        pos = self.feedback["positive"]
        neg = self.feedback["negative"]
        if neg > pos:
            return "cautious"
        else:
            return "confident"
