from pydantic import BaseModel, Field

class Nugget(BaseModel):
    reason: str = Field(..., title="Why it’s insightful")
    excerpt: str = Field(..., title="Excerpt")
