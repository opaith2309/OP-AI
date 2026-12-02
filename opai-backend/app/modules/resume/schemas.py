from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Short = Annotated[str, StringConstraints(max_length=300)]
Long = Annotated[str, StringConstraints(max_length=6000)]

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Education(Strict):
    school: Short = ''
    degree: Short = ''
    dates: Short = ''
    score: Short = ''

class Skill(Strict):
    l: Short = ''
    v: Long = ''

class Experience(Strict):
    role: Short = ''
    org: Short = ''
    dates: Short = ''
    bullets: Long = ''

class Project(Strict):
    name: Short = ''
    tech: Short = ''
    bullets: Long = ''

class Resume(Strict):
    name: Short = ''
    title: Short = ''
    email: Short = ''
    phone: Short = ''
    location: Short = ''
    links: Long = ''
    summary: Long = ''
    edu: list[Education] = Field(default_factory=lambda: [Education()], max_length=20)
    skills: list[Skill] = Field(default_factory=lambda: [Skill(l='Languages')], max_length=30)
    exp: list[Experience] = Field(default_factory=list, max_length=20)
    projects: list[Project] = Field(default_factory=list, max_length=20)
    extras: Long = ''

class Template(Strict):
    layout: Literal['classic', 'modern', 'minimal', 'elegant', 'compact'] = 'classic'
    font: Literal['sans', 'serif'] = 'sans'
    accent: str = Field('#1F2937', pattern=r'^#[0-9a-fA-F]{6}$')

class Target(Strict):
    company: Short = ''
    role: Short = 'sde'
    jd: str = Field('', max_length=20000)

class Workspace(Strict):
    tab: Literal['models', 'build', 'analyse', 'improve', 'personalize'] = 'models'
    r: Resume = Field(default_factory=Resume)
    tpl: Template = Field(default_factory=Template)
    sample: Short = ''
    target: Target = Field(default_factory=Target)
    pasted: str = Field('', max_length=40000)
    aco: Short = ''
    ajd: str = Field('', max_length=20000)
    src: Literal['built', 'paste'] = 'built'
    imode: Literal['built', 'paste'] = 'built'
    ipaste: str = Field('', max_length=40000)

class Save(Strict):
    revision: int = Field(ge=0)
    data: Workspace
    checkpoint: str = Field('', max_length=80)

class VersionAction(Strict):
    revision: int = Field(ge=1)

class Analysis(Strict):
    text: str = Field(min_length=30, max_length=40000)
    keywords: list[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = Field(default_factory=list, max_length=250)

class Extract(Strict):
    filename: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=2796204)

class AIInput(Strict):
    task: Literal['review', 'rewrite', 'tailor']
    text: str = Field(min_length=3, max_length=20000)
    job: str = Field('', max_length=12000)
    role: Short = ''
    company: Short = ''

class AIResult(Strict):
    feedback: str = Field(min_length=1, max_length=12000)
    suggestion: str = Field('', max_length=4000)
    cover_letter: str = Field('', max_length=8000)

class Export(Strict):
    resume: Resume
    format: Literal['txt','docx'] = 'docx'
    tpl: Template = Field(default_factory=Template)
