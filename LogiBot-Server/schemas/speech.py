#schema for the speech router
from datetime import date

from pydantic import BaseModel

class InputText(BaseModel):
    message:str

    