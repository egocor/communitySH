from django import forms
from .models import Instance
from .config_models import GitHubConfig
import requests
import os

class InstanceForm(forms.ModelForm):
    github_repo = forms.ChoiceField(
        required=False,
        label="Repositorio de GitHub (opcional)",
        help_text="Selecciona un repositorio para clonar módulos personalizados"
    )
    github_branch = forms.CharField(
        required=False,
        initial='main',
        label="Rama de GitHub",
        help_text="Rama del repositorio a utilizar"
    )
    
    # New fields for automatic Nginx/SSL configuration
    auto_configure_domain = forms.BooleanField(
        required=False,
        initial=True,
        label="Configurar dominio y SSL automáticamente",
        help_text="Configura Nginx y genera certificado SSL al crear la instancia"
    )
    ssl_email = forms.EmailField(
        required=False,
        label="Email para SSL (Let's Encrypt)",
        help_text="Email para notificaciones de Let's Encrypt"
    )
    
    class Meta:
        model = Instance
        fields = ['name', 'odoo_version', 'github_repo', 'github_branch', 'database_name', 'custom_domain']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'mi-empresa'}),
            'github_branch': forms.TextInput(attrs={'placeholder': 'main'}),
            'database_name': forms.TextInput(attrs={'placeholder': 'Dejar vacío para auto-detección'}),
            'custom_domain': forms.TextInput(attrs={'placeholder': 'ejemplo.mxcluster.com'}),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Get repositories from GitHub
        repos = [('', '-- Ninguno --')]
        
        if user:
            try:
                github_config = GitHubConfig.objects.get(user=user)
                if github_config.personal_access_token:
                    headers = {
                        'Authorization': f'token {github_config.personal_access_token}',
                        'Accept': 'application/vnd.github.v3+json'
                    }
                    
                    # Get user repos
                    response = requests.get(
                        'https://api.github.com/user/repos',
                        headers=headers,
                        params={'per_page': 100, 'sort': 'updated'}
                    )
                    
                    if response.status_code == 200:
                        for repo in response.json():
                            repos.append((repo['clone_url'], f"{repo['full_name']}"))
            except GitHubConfig.DoesNotExist:
                pass
            except Exception as e:
                print(f"Error fetching GitHub repos: {e}")
        
        self.fields['github_repo'].choices = repos
        
        # Set default SSL email from user
        if user and user.email:
            self.fields['ssl_email'].initial = user.email
        
        # Get domain from environment
        domain_base = os.environ.get('DOMAIN', 'mxcluster.com')
        if not self.instance.pk:  # Only for new instances
            self.fields['custom_domain'].help_text = f"Ejemplo: {self.initial.get('name', 'nombre')}.{domain_base}"
        
        # Update widget classes for Shadcn styling
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({
                    'class': 'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2'
                })
            elif isinstance(field.widget, forms.TextInput) or isinstance(field.widget, forms.EmailInput):
                field.widget.attrs.update({
                    'class': 'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2'
                })
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({
                    'class': 'h-4 w-4 rounded border-gray-300 text-primary focus:ring-2 focus:ring-primary'
                })
