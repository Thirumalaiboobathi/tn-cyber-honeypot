import boto3
from strands import Agent
from strands.models import BedrockModel

from .config import settings


def make_model(**kw) -> BedrockModel:
    if not settings.bedrock_model_id:
        raise RuntimeError("BEDROCK_MODEL_ID not set")
    session = boto3.Session(profile_name=settings.aws_profile or None, region_name=settings.aws_region)
    return BedrockModel(model_id=settings.bedrock_model_id, boto_session=session, **kw)


def ping() -> str:
    agent = Agent(model=make_model(temperature=0.2, max_tokens=50), callback_handler=None)
    return str(agent("Reply with exactly: pong")).strip()
