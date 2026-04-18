from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Book",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=500)),
                ("author", models.CharField(max_length=300)),
                ("description", models.TextField(blank=True)),
                ("rating", models.DecimalField(blank=True, decimal_places=2, max_digits=3, null=True)),
                ("reviews_count", models.IntegerField(default=0)),
                ("url", models.URLField(blank=True, max_length=1000)),
                ("genre", models.CharField(blank=True, max_length=100)),
                ("summary", models.TextField(blank=True)),
                ("sentiment", models.CharField(blank=True, max_length=50)),
                ("cover_image_url", models.URLField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "books",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ChatHistory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("session_id", models.CharField(default="default", max_length=100)),
                ("question", models.TextField()),
                ("answer", models.TextField()),
                ("sources", models.JSONField(default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "chat_history",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="BookChunk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content", models.TextField()),
                ("chunk_index", models.IntegerField()),
                ("embedding_id", models.CharField(blank=True, max_length=100)),
                ("token_count", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="books.book")),
            ],
            options={
                "db_table": "book_chunks",
                "ordering": ["book", "chunk_index"],
            },
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["title"], name="books_title_8d92ec_idx"),
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["author"], name="books_author_87db68_idx"),
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["rating"], name="books_rating_2758b0_idx"),
        ),
        migrations.AddIndex(
            model_name="bookchunk",
            index=models.Index(fields=["book", "chunk_index"], name="book_chunks_book_id_87831f_idx"),
        ),
    ]

