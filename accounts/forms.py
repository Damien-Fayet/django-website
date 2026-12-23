from django.contrib.auth.forms import UserCreationForm
from django import forms
from django.contrib.auth.models import User

from .models import Questionnaire

        
class UserRegisterForm(UserCreationForm):
    username = forms.CharField( 
        label='Nom d\'utilisateur',
        required=True,
        help_text='Choisissez un nom unique pour vous identifier dans le calendrier.',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Votre nom d\'utilisateur'
        })
    )
    
    email = forms.EmailField(
        label='Email',
        required=False,
        help_text='Facultatif. Il n\'y a pas de réinitialisation automatique : en cas d\'oubli de mot de passe, demandez à Damien.',
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'votre.email@exemple.com (facultatif)'
        })
    )
    
    password1 = forms.CharField(
        label='Mot de passe',
        required=True,
        help_text='Choisis ce que tu veux, tant que tu t\'en souviens.',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Choisissez un mot de passe sécurisé'
        })
    )
    
    password2 = forms.CharField(
        label='Confirmation du mot de passe',
        required=True,
        help_text='Entrez le même mot de passe pour confirmation.',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Confirmez votre mot de passe'
        })
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super(UserRegisterForm, self).__init__(*args, **kwargs)
        # Messages d'erreur personnalisés en français
        self.error_messages = {
            'password_mismatch': 'Les deux mots de passe ne correspondent pas.',
        }


class QuestionnaireForm(forms.ModelForm):
    """Trois questions, toutes facultatives, mais un envoi entièrement vide est refusé (sauf pour tout effacer)."""

    class Meta:
        model = Questionnaire
        fields = ["liked", "to_change", "email"]
        widgets = {
            "liked": forms.Textarea(attrs={"class": "input", "rows": 3}),
            "to_change": forms.Textarea(attrs={"class": "input", "rows": 3}),
            "email": forms.EmailInput(attrs={
                "class": "input", "autocomplete": "email", "placeholder": "votre.email@exemple.com",
                "aria-describedby": "avis-email-aide"}),
        }
        error_messages = {"email": {"invalid": "Cette adresse e-mail ne semble pas valide."}}

    def clean(self):
        data = super().clean()
        if self.instance.pk is None and not self.errors and not any(data.get(name) for name in self.fields):
            raise forms.ValidationError("Répondez à au moins une question avant d'envoyer.")
        return data
