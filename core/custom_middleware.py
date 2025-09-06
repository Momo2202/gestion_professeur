# core/middleware.py
from django.utils.deprecation import MiddlewareMixin
from core.models.annee_model import AnneeAcademique
from core.models.annexe_model import Annexe
from core.models.universite_model import Universite

class AnneeAcademiqueMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.user.is_authenticated:
            # Récupérer l'année académique active de la session
            annee_id = request.session.get('annee_academique_id')
            
            if annee_id:
                try:
                    request.annee_academique = AnneeAcademique.objects.get(id=annee_id)
                except AnneeAcademique.DoesNotExist:
                    request.annee_academique = None
                    request.session['annee_academique_id'] = None
            else:
                request.annee_academique = None
                
class SessionCleanupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Nettoyer les IDs de session qui pointent vers des objets inexistants
        universite_id = request.session.get('universite_id')
        if universite_id:
            if not Universite.objects.filter(id=universite_id, active=True).exists():
                request.session['universite_id'] = None
        
        annexe_id = request.session.get('annexe_id')
        if annexe_id:
            if not Annexe.objects.filter(id=annexe_id, active=True).exists():
                request.session['annexe_id'] = None
        
        annee_id = request.session.get('annee_academique_id')
        if annee_id:
            if not AnneeAcademique.objects.filter(id=annee_id, active=True).exists():
                request.session['annee_academique_id'] = None

        response = self.get_response(request)
        return response