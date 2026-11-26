from pydantic import BaseModel, Field, field_validator


class SiteInput(BaseModel):
    site_code: str = Field(min_length=1, max_length=24)
    name: str = Field(min_length=2, max_length=120)

    @field_validator("site_code")
    @classmethod
    def check_code(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("站点编号不能为空")
        return value

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("站点名称至少两个字符")
        return value


class SiteEntry(SiteInput):
    id: int
    created_by: str
