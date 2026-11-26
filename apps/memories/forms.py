from django import forms
from django.forms import modelformset_factory

from .models import CapsuleContribution, Prediction, Reflection


class ContributionForm(forms.ModelForm):
    class Meta:
        model = CapsuleContribution
        fields = ("letter_text", "group_message")
        widgets = {
            "letter_text": forms.Textarea(attrs={"rows": 12, "maxlength": 20000}),
            "group_message": forms.Textarea(attrs={"rows": 5, "maxlength": 5000}),
        }


class PredictionForm(forms.ModelForm):
    class Meta:
        model = Prediction
        fields = ("statement", "category", "expected_by_date")
        widgets = {"statement": forms.TextInput(), "expected_by_date": forms.DateInput(attrs={"type": "date"})}


PredictionFormSet = modelformset_factory(
    Prediction,
    form=PredictionForm,
    extra=1,
    can_delete=True,
    max_num=12,
    validate_max=True,
    absolute_max=13,
)


class ReflectionForm(forms.ModelForm):
    class Meta:
        model = Reflection
        fields = ("outcome", "body")
        widgets = {"body": forms.Textarea(attrs={"rows": 8, "maxlength": 10000})}
