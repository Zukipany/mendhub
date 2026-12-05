from django.db import models


class Skill(models.Model):
    """A repair skill category: fixers have skills, items need them."""

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    description = models.TextField(blank=True, max_length=300)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
