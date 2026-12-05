from peewee import *

db = SqliteDatabase("tuxbook.db")

class BaseModel(Model):
    class Meta:
        database = db

class Book(BaseModel):
    title = TextField()
    author = TextField()
    file_name = TextField()
    current_ch = IntegerField()
    ch_progress = FloatField(default=0)
    last_opened = DateTimeField()
    size = FloatField()
    finished = BooleanField()

class Chapter(BaseModel):
    book = ForeignKeyField(Book, backref="chapters", on_delete="CASCADE")
    chapter_num = IntegerField()
    title = TextField(null=True)
    html = TextField()

    class Meta:
        indexes = (
            # unique + indexed (book, chapter_index), same as the SQL version
            (("book", "chapter_num"), True),
        )

class History(BaseModel):
    book = ForeignKeyField(Book, backref="history", on_delete="CASCADE")
    start_time = DateTimeField()
    end_time = DateTimeField()
    minutes = IntegerField()

    class Meta:
        indexes = (
            (("book", "start_time"), False),
        )

db.connect()
db.create_tables([Book, Chapter, History])