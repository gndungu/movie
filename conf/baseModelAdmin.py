from django import forms
from django.contrib import admin
from django.conf import settings
from django.db import models
from django.db.models import ImageField, TextField
from django.utils.html import format_html


class BaseModelAdmin(admin.ModelAdmin):
    actions_on_bottom = True
    actions_on_top = False

    def image_tag(self, obj, field_name):
        if hasattr(obj, field_name):
            image_field = getattr(obj, field_name)
            if image_field:
                return format_html('<img src="{}" style="max-width:80px;max-height:80px"/>'.format(image_field.url))
        return ""

    def created_date(self, obj):
        return obj.creation_date.strftime("%Y-%m-%d %H:%M:%S")

    created_date.short_description = "Created At"

    def updated_date(self, obj):
        return obj.creation_date.strftime("%Y-%m-%d %H:%M:%S")

    updated_date.short_description = "Updated At"

    def get_list_display(self, request):
        model = self.model
        list_display = [field.name for field in model._meta.fields if
                        field.name not in ['id', 'created_date', 'updated_date', 'created_at', 'description', 'remark',
                                           'remarks', 'updated_by',
                                           'updated_at', 'created_by'] and not isinstance(field, models.TextField)]
        # Check for image fields dynamically
        for field in model._meta.fields:
            if isinstance(field, models.ImageField):
                list_display.remove(field.name)

                def image_field(obj, field_name=field.name):
                    return self.image_tag(obj, field_name)

                image_field.short_description = field.verbose_name.capitalize()
                list_display.append(image_field)
        return list_display + ['created_date', 'updated_date', 'created_by']

    def get_search_fields(self, request):
        model = self.model
        excluded_field_names = ['id', 'updated_date']
        # search_fields = [field.name for field in model._meta.fields]
        search_fields = []
        for field in model._meta.fields:
            if (
                    not field.is_relation
                    and field.name not in excluded_field_names
                    and field.related_model is None
            ):
                search_fields.append(field.name)

        return search_fields

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        formfield = super().formfield_for_foreignkey(db_field, request, **kwargs)

        # Update empty label for the foreign key field
        formfield.empty_label = 'Choose'

        return formfield

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            # Filter the queryset to show only results for the current user
            try:
                queryset = queryset.filter(created_by=request.user)
            except Exception as e:
                pass

        return queryset

    def save_model(self, request, obj, form, change):
        # raise Exception(request.user)
        if not change and hasattr(obj, 'created_by') and not obj.created_by:
            obj.created_by = request.user
        if change and hasattr(obj, 'created_by') and not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for instance in instances:
            if not instance.created_by:
                instance.created_by = request.user
            instance.save()
        formset.save_m2m()
        super().save_formset(request, form, formset, change)

    def get_form(self, request, obj=None, change=False, **kwargs):
        # Ensure self.exclude is a tuple (or empty tuple if None)
        self.exclude = tuple(self.exclude) if self.exclude else ()

        # Ensure `created_by` is included for superusers
        if request.user.is_superuser:
            self.exclude = tuple(field for field in self.exclude if field != "created_by")
        else:
            self.exclude += ("created_by",)

        form = super().get_form(request, obj, change=False, **kwargs)

        # Loop through the fields and set 'required' based on the model
        for field_name, field in form.base_fields.items():
            try:
                model_field = form._meta.model._meta.get_field(field_name)
            except Exception:
                # Field is not present on the model, skip
                continue
            if not isinstance(model_field, models.BooleanField):
                # Set 'required' only if the field is not nullable
                field.required = model_field.null is False

            # Check if the field is a DateField
            # if isinstance(field, forms.DateField):
            #     # Update widget to use HTML5 date input type
            #     field.widget = forms.DateInput(attrs={'type': 'date', 'class' : 'form-control'})

            # Check if the field is a ForeignKey (dropdown/select)
            if isinstance(model_field, models.ForeignKey):
                related_model = model_field.related_model  # Get the related model

                if request.user.is_superuser:
                    field.queryset = related_model.objects.all()
                else:
                    try:
                        field.queryset = related_model.objects.filter(created_by=request.user)
                    except Exception as e:
                        from utils.functions import log_error
                        log_error()
                        field.queryset = related_model.objects.all()

        return form

    def get_inline_instances(self, request, obj=None):
        inline_instances = super().get_inline_instances(request, obj)

        # Loop through the inlines and set required fields where necessary
        for inline in inline_instances:
            formset = inline.get_formset(request, obj)
            for field_name, field in formset.form.base_fields.items():

                if formset.form._meta.model._meta.get_field(field_name).null is False:
                    field.required = True

        return inline_instances


class BaseTabularInLine(admin.TabularInline):

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        formfield = super().formfield_for_foreignkey(db_field, request, **kwargs)

        # Set the empty label for foreign key fields to "Choose"
        formfield.empty_label = 'Choose'

        return formfield


class BaseStackedInLine(admin.StackedInline):

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        formfield = super().formfield_for_foreignkey(db_field, request, **kwargs)

        # Set the empty label for foreign key fields to "Choose"
        formfield.empty_label = 'Choose'

        return formfield


def register_all_models(app, exclude=[]):
    for model in app.get_models():
        try:
            admin_class_name = f'{model.__name__}Admin'
            if admin_class_name in exclude:
                continue
            admin_class = type(admin_class_name, (BaseModelAdmin,), {'model': model})
            admin.site.register(model, admin_class)
        except admin.sites.AlreadyRegistered:
            pass
c