from sqlalchemy import CheckConstraint, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EmbeddingModel(Base):
    __tablename__ = "embedding_model"
    __table_args__ = (CheckConstraint("only_row", name="ck_embedding_model_only_row"),)

    only_row: Mapped[bool] = mapped_column(primary_key=True, server_default=text("true"))
    name: Mapped[str] = mapped_column(Text, nullable=False)
