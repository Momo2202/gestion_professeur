# auth_views.py
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model, authenticate, login, logout
from django.contrib import messages
from django.views.decorators.http import require_POST
from core.models.annee_model import AnneeAcademique
from core.models.annexe_model import Annexe
from core.models.demande_compte_model import DemandeCompte
from core.models.etudiant_model import Etudiant
from core.models.classe_model import Classe
from core.models.universite_model import Universite
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

User = get_user_model()

def liste_demandes(request):
    user = request.user
    universite_id = request.session.get('universite_id')

    if user.role != "PROFESSEUR":
        demandes = DemandeCompte.objects.none()
    else:
        qs = DemandeCompte.objects.filter(statut="EN_ATTENTE").select_related(
            'classe__annee',
            'classe__filiere__annexe__universite'
        )
        if universite_id:
            qs = qs.filter(classe__filiere__annexe__universite_id=universite_id)

        demandes = qs.order_by('classe__annee__libelle', 'classe__nom', 'prenom')

    return render(request, "auth/liste_demandes.html", {
        "demandes": demandes,
        "total_demandes": demandes.count()  # Ajouter le count pour les statistiques
    })

def valider_demande(request, demande_id):
    demande = get_object_or_404(DemandeCompte, id=demande_id)
    user, created = User.objects.get_or_create(
        email=demande.email,
        defaults={
            'role': 'ETUDIANT',
            'first_name': demande.prenom,  # Ajouter first_name
            'last_name': demande.nom       # Ajouter last_name
        }
    )
    
    if created:
        user.set_password(demande.mot_de_passe)
        user.save()
        
        Etudiant.objects.get_or_create(
            user=user,
            defaults={
                'prenom': demande.prenom,
                'nom': demande.nom,
                'classe': demande.classe,
                'actif': True
            }
        )
        
        demande.statut = "VALIDE"
        demande.save()
        
        # Envoi de l'email de confirmation
        try:
            subject = "Votre compte étudiant a été validé"
            
            # Préparation du contenu HTML
            context = {
                'prenom': demande.prenom,
                'nom': demande.nom,
                'email': demande.email,
                'classe': demande.classe.nom if demande.classe else "Non spécifiée",
                'universite': demande.classe.filiere.annexe.universite.nom if demande.classe else "",
                'login_url': request.build_absolute_uri('/login/')
            }
            
            html_message = render_to_string('emails/compte_valide.html', context)
            plain_message = strip_tags(html_message)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[demande.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            messages.success(request, f"La demande de {demande.prenom} {demande.nom} a été validée et un email de confirmation a été envoyé.")
            
        except Exception as e:
            messages.warning(request, f"Compte validé mais échec de l'envoi de l'email: {str(e)}")
        
        return redirect("liste_demandes")

def refuser_demande(request, demande_id):
    demande = get_object_or_404(DemandeCompte, id=demande_id)
    demande.statut = "REFUSE"
    demande.save()

    messages.success(request, f"La demande de {demande.prenom} {demande.nom} a été refusée avec succès.")
    return redirect("liste_demandes")

def login_view(request):
    universites = Universite.objects.filter(active=True).order_by('nom')
    
    if request.method == "POST":
        email = request.POST['email']
        password = request.POST['password']
        universite_id = request.POST.get('universite')

        user = authenticate(request, email=email, password=password)
        if user is not None:
            login(request, user)

            if user.role == "ETUDIANT":
                etudiant_obj = Etudiant.objects.filter(user=user).first()
                if etudiant_obj:
                    request.session['classe_id'] = etudiant_obj.classe.id
                    request.session['universite_id'] = etudiant_obj.classe.filiere.annexe.universite.id
                    request.session['annee_academique_id'] = etudiant_obj.classe.annee.id
                    request.session['annexe_id'] = etudiant_obj.classe.filiere.annexe.id

            elif user.role == "PROFESSEUR":
                # CORRECTION : Réinitialiser l'annexe à None par défaut
                request.session['annexe_id'] = None
                
                if universite_id:
                    try:
                        universite = Universite.objects.get(id=universite_id, active=True)
                        request.session['universite_id'] = universite.id
                        
                        # Récupérer l'année active pour cette université
                        annee_active = AnneeAcademique.objects.filter(
                            annexe__universite_id=universite.id,
                            active=True
                        ).first()
                        if annee_active:
                            request.session['annee_academique_id'] = annee_active.id
                        
                    except Universite.DoesNotExist:
                        messages.error(request, 'Université sélectionnée invalide')
                        return render(request, 'auth/login.html', {
                            'universites': universites
                        })
                else:
                    messages.error(request, 'Veuillez sélectionner une université')
                    return render(request, 'auth/login.html', {
                        'universites': universites
                    })

            messages.success(request, f"Connexion réussie. Bienvenue {user.email} !")
            return redirect('etudiant_list')
        else:
            messages.error(request, 'Email ou mot de passe incorrect')
    
    return render(request, 'auth/login.html', {
        'universites': universites
    })
    
def get_default_universite():
    """Retourne la première université active ou None"""
    return Universite.objects.filter(active=True).first()

def get_annees_by_universite(request, universite_id):
    if universite_id == "0":
        annees = AnneeAcademique.objects.filter(active=True).order_by('-date_debut')
    else:
        annees = AnneeAcademique.objects.filter(
            annexe__universite_id=universite_id,
            active=True
        ).order_by('-date_debut')
    data = [{'id': a.id, 'libelle': a.libelle} for a in annees]
    return JsonResponse(data, safe=False)

def logout_view(request):
    logout(request)
    messages.success(request, "Vous vous êtes déconnecté avec succès.")
    return redirect('login')

@require_POST
def valider_multiple_demandes(request):
    ids = request.POST.getlist('demandes_ids')
    action = request.POST.get('action')
    
    for demande_id in ids:
        demande = get_object_or_404(DemandeCompte, id=demande_id)
        
        if action == "valider":
            user, created = User.objects.get_or_create(
                email=demande.email,
                defaults={'role': 'ETUDIANT', 'first_name': demande.prenom, 'last_name': demande.nom}
            )
            
            if created:
                user.set_password(demande.mot_de_passe)
                user.save()
                
                Etudiant.objects.get_or_create(
                    user=user,
                    defaults={
                        'prenom': demande.prenom,
                        'nom': demande.nom,
                        'classe': demande.classe,
                        'actif': True
                    }
                )
                
                demande.statut = "VALIDE"
                demande.save()
                
                # Envoi de l'email pour les validations multiples
                try:
                    subject = "Votre compte étudiant a été validé"
                    
                    context = {
                        'prenom': demande.prenom,
                        'nom': demande.nom,
                        'email': demande.email,
                        'classe': demande.classe.nom if demande.classe else "Non spécifiée",
                        'universite': demande.classe.filiere.annexe.universite.nom if demande.classe else "",
                        'login_url': request.build_absolute_uri('/login/')
                    }
                    
                    html_message = render_to_string('emails/compte_valide.html', context)
                    plain_message = strip_tags(html_message)
                    
                    send_mail(
                        subject=subject,
                        message=plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[demande.email],
                        html_message=html_message,
                        fail_silently=True,  # Silent pour les batchs
                    )
                    
                except Exception:
                    # On continue même si un email échoue
                    pass
                    
        elif action == "refuser":
            demande.statut = "REFUSE"
            demande.save()
    
    messages.success(request, "Les demandes sélectionnées ont été traitées avec succès.")
    return redirect('liste_demandes')

@require_POST
def switch_universite(request):
    if request.user.is_authenticated and request.user.role == "PROFESSEUR":
        universite_id = request.POST.get("universite")
        
        if universite_id == "0":
            request.session['universite_id'] = None
            request.session['annee_academique_id'] = None
            request.session['annexe_id'] = None
            
            return JsonResponse({
                'success': True,
                'universite_nom': 'Global',
                'annexe_nom': None,
                'user_role': request.user.role,
                'user_full_name': request.user.get_full_name() or request.user.username
            })
        else:
            try:
                universite = Universite.objects.get(id=universite_id, active=True)
                request.session['universite_id'] = int(universite_id)
                
                # Réinitialiser l'annexe et l'année académique
                request.session['annexe_id'] = None
                request.session['annee_academique_id'] = None
                
                return JsonResponse({
                    'success': True,
                    'universite_nom': universite.nom,
                    'annexe_nom': None,
                    'user_role': request.user.role,
                    'user_full_name': request.user.get_full_name() or request.user.username
                })
            except Universite.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Université invalide'})
    
    return JsonResponse({'success': False, 'error': 'Non autorisé'})

@require_POST
def switch_annexe(request):
    if request.user.is_authenticated and request.user.role == "PROFESSEUR":
        annexe_id = request.POST.get("annexe")
        
        if annexe_id == "0":
            request.session['annexe_id'] = None
            
            return JsonResponse({
                'success': True,
                'annexe_nom': 'Toutes les annexes',
                'user_role': request.user.role,
                'user_full_name': request.user.get_full_name() or request.user.username
            })
        else:
            try:
                annexe = Annexe.objects.get(id=annexe_id, active=True)
                request.session['annexe_id'] = int(annexe_id)
                
                return JsonResponse({
                    'success': True,
                    'annexe_nom': annexe.nom,
                    'user_role': request.user.role,
                    'user_full_name': request.user.get_full_name() or request.user.username
                })
            except Annexe.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Annexe invalide'})
    
    return JsonResponse({'success': False, 'error': 'Non autorisé'})

def get_annexes_by_universite(request, universite_id):
    annexes = Annexe.objects.filter(universite_id=universite_id, active=True).order_by('nom')
    data = [{'id': a.id, 'nom': a.nom} for a in annexes]
    return JsonResponse(data, safe=False)