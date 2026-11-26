from django import forms


class InvitationForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "friend@example.com"}))

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
