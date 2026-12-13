"""Canonical skill names, aliases, and output categories."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    category: str
    aliases: tuple[str, ...] = ()

    @property
    def terms(self) -> tuple[str, ...]:
        return (self.name, *self.aliases)


SKILL_DICTIONARY = (
    # Programming languages and web technologies
    SkillDefinition("Python", "technical_skills"),
    SkillDefinition("Java", "technical_skills"),
    SkillDefinition("JavaScript", "technical_skills", ("JS", "ECMAScript")),
    SkillDefinition("TypeScript", "technical_skills", ("TS",)),
    SkillDefinition("C", "technical_skills"),
    SkillDefinition("C++", "technical_skills", ("CPP",)),
    SkillDefinition("C#", "technical_skills", ("C Sharp",)),
    SkillDefinition("PHP", "technical_skills"),
    SkillDefinition("Ruby", "technical_skills"),
    SkillDefinition("Kotlin", "technical_skills"),
    SkillDefinition("Swift", "technical_skills"),
    SkillDefinition("Rust", "technical_skills"),
    SkillDefinition("Scala", "technical_skills"),
    SkillDefinition("Bash", "technical_skills", ("Shell scripting",)),
    SkillDefinition("HTML", "technical_skills"),
    SkillDefinition("CSS", "technical_skills"),
    # Frameworks and libraries
    SkillDefinition("React", "technical_skills", ("React.js", "ReactJS")),
    SkillDefinition("Angular", "technical_skills", ("AngularJS",)),
    SkillDefinition("Vue.js", "technical_skills", ("Vue", "VueJS")),
    SkillDefinition("Node.js", "technical_skills", ("NodeJS",)),
    SkillDefinition("FastAPI", "technical_skills"),
    SkillDefinition("Django", "technical_skills"),
    SkillDefinition("Flask", "technical_skills"),
    SkillDefinition("SQLAlchemy", "technical_skills"),
    SkillDefinition("Pandas", "technical_skills"),
    SkillDefinition("NumPy", "technical_skills"),
    SkillDefinition("scikit-learn", "technical_skills", ("sklearn", "scikit learn")),
    SkillDefinition("TensorFlow", "technical_skills", ("TF",)),
    SkillDefinition("PyTorch", "technical_skills", ("Torch",)),
    SkillDefinition("Keras", "technical_skills"),
    # Databases, query languages, and data / AI skills
    SkillDefinition("SQL", "technical_skills"),
    SkillDefinition("PostgreSQL", "technical_skills", ("Postgres", "Postgre")),
    SkillDefinition("MySQL", "technical_skills"),
    SkillDefinition("SQLite", "technical_skills"),
    SkillDefinition("MongoDB", "technical_skills", ("Mongo",)),
    SkillDefinition("Redis", "technical_skills"),
    SkillDefinition("Microsoft SQL Server", "technical_skills", ("MS SQL Server",)),
    SkillDefinition("Machine Learning", "technical_skills", ("ML",)),
    SkillDefinition("Deep Learning", "technical_skills", ("DL",)),
    SkillDefinition("Natural Language Processing", "technical_skills", ("NLP",)),
    SkillDefinition("Computer Vision", "technical_skills"),
    SkillDefinition("Data Analysis", "technical_skills", ("Data Analytics",)),
    SkillDefinition("Data Science", "technical_skills"),
    SkillDefinition("Statistics", "technical_skills", ("Statistical Analysis",)),
    # Tools and platforms
    SkillDefinition("Git", "tools"),
    SkillDefinition("GitHub", "tools"),
    SkillDefinition("GitLab", "tools"),
    SkillDefinition("Docker", "tools"),
    SkillDefinition("Kubernetes", "tools", ("K8s",)),
    SkillDefinition("AWS", "tools", ("Amazon Web Services",)),
    SkillDefinition("Microsoft Azure", "tools", ("Azure",)),
    SkillDefinition("Google Cloud", "tools", ("GCP", "Google Cloud Platform")),
    SkillDefinition("Jupyter", "tools", ("Jupyter Notebook",)),
    SkillDefinition("Microsoft Excel", "tools", ("Excel",)),
    SkillDefinition("Power BI", "tools"),
    SkillDefinition("Tableau", "tools"),
    SkillDefinition("Linux", "tools"),
    SkillDefinition("Jira", "tools"),
    SkillDefinition("Figma", "tools"),
    # Soft skills
    SkillDefinition("Communication", "soft_skills", ("Verbal Communication", "Written Communication")),
    SkillDefinition("Teamwork", "soft_skills", ("Team Work", "Collaboration")),
    SkillDefinition("Leadership", "soft_skills"),
    SkillDefinition("Problem Solving", "soft_skills", ("Problem-Solving",)),
    SkillDefinition("Critical Thinking", "soft_skills"),
    SkillDefinition("Adaptability", "soft_skills", ("Flexible",)),
    SkillDefinition("Time Management", "soft_skills"),
    SkillDefinition("Project Management", "soft_skills"),
    SkillDefinition("Creativity", "soft_skills", ("Creative Thinking",)),
    SkillDefinition("Attention to Detail", "soft_skills"),
    SkillDefinition("Customer Service", "soft_skills"),
    SkillDefinition("Negotiation", "soft_skills"),
)
