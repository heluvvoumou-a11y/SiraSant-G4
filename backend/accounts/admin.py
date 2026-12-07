from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import JournalAction


@admin.register(JournalAction)
class JournalActionAdmin(admin.ModelAdmin):
    list_display = ("date_action", "utilisateur", "action", "cible", "adresse_ip")
    list_filter = ("action", "date_action")
    search_fields = ("utilisateur__username", "cible", "details", "adresse_ip")
    readonly_fields = ("utilisateur", "action", "cible", "details", "adresse_ip", "date_action")
    ordering = ("-date_action",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False