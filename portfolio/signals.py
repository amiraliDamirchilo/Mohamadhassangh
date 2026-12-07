"""Delete uploaded files from storage (Vercel Blob or media/) when they are
replaced or their row is deleted, so the store doesn't fill up with orphans."""

import logging

from django.db.models import FileField
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Project, SiteContent

log = logging.getLogger(__name__)
MODELS_WITH_FILES = (Project, SiteContent)


def _file_fields(model):
    return [f for f in model._meta.get_fields() if isinstance(f, FileField)]


def _remove(storage, name):
    try:
        storage.delete(name)
    except Exception:  # never block a save/delete because cleanup failed
        log.warning("Could not delete old file %s", name, exc_info=True)


@receiver(pre_save)
def remember_old_files(sender, instance, **kwargs):
    if sender not in MODELS_WITH_FILES or not instance.pk:
        return
    old = sender.objects.filter(pk=instance.pk).first()
    instance._old_files = {
        f.name: getattr(old, f.name) for f in _file_fields(sender)
    } if old else {}


@receiver(post_save)
def delete_replaced_files(sender, instance, **kwargs):
    if sender not in MODELS_WITH_FILES:
        return
    for field_name, old_file in getattr(instance, "_old_files", {}).items():
        new_name = getattr(instance, field_name).name
        if old_file and old_file.name and old_file.name != new_name:
            _remove(old_file.storage, old_file.name)
    instance._old_files = {}


@receiver(post_delete)
def delete_files_with_row(sender, instance, **kwargs):
    if sender not in MODELS_WITH_FILES:
        return
    for field in _file_fields(sender):
        file = getattr(instance, field.name)
        if file and file.name:
            _remove(file.storage, file.name)
