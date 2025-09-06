# etudiant_views.py
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from core.models.annexe_model import Annexe
from core.models.etudiant_model import Etudiant
from core.models.classe_model import Classe
from core.models.annee_model import AnneeAcademique
from core.models.filiere_model import Filiere
from core.models.universite_model import Universite
from django.contrib import messages

User = get_user_model()

User = get_user_model()

def etudiant_list(request, classe_id=None):
    user = request.user
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    classe = None
    responsable_classe = None
    telephone_responsable = None
    responsable_id = None

    # Charger seulement les étudiants actifs avec sélection optimisée
    etudiants = Etudiant.objects.filter(actif=True).select_related(
        'user', 'classe', 'classe__filiere', 'classe__filiere__annexe', 'classe__filiere__annexe__universite'
    ).prefetch_related('classe__annee')

    # Filtrage par classe si spécifiée
    if classe_id:
        classe = get_object_or_404(Classe, id=classe_id)
        etudiants = etudiants.filter(classe_id=classe_id)
        
        # Récupération du responsable
        responsable_data = request.session.get(f'responsable_classe_{classe_id}')
        if responsable_data:
            try:
                if isinstance(responsable_data, (list, tuple)) and len(responsable_data) >= 2:
                    responsable_id = responsable_data[0]
                    telephone_responsable = responsable_data[1]
                    responsable = Etudiant.objects.filter(id=responsable_id, actif=True).first()
                    if responsable:
                        responsable_classe = f"{responsable.prenom} {responsable.nom}"
            except (ValueError, TypeError):
                # Nettoyer les données corrompues
                if f'responsable_classe_{classe_id}' in request.session:
                    del request.session[f'responsable_classe_{classe_id}']

    # Filtrage par rôle utilisateur
    if user.role == "ETUDIANT":
        if hasattr(user, 'etudiant') and user.etudiant.classe:
            classe = user.etudiant.classe
            etudiants = etudiants.filter(classe_id=user.etudiant.classe.id)
            
    elif user.role == "PROFESSEUR":
        if universite_id:
            etudiants = etudiants.filter(classe__filiere__annexe__universite_id=universite_id)
        if annee_id:
            etudiants = etudiants.filter(classe__annee_id=annee_id)

    # Statistiques pour l'affichage
    total_etudiants = etudiants.count()

    return render(request, 'etudiant/etudiant_list.html', {
        'etudiants': etudiants,
        'classe': classe,
        'responsable_classe': responsable_classe,
        'telephone_responsable': telephone_responsable,
        'responsable_id': responsable_id,
        'total_etudiants': total_etudiants
    })

def etudiant_create(request, classe_id=None):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Accès refusé")
        return redirect('etudiant_list')

    universite_id = request.session.get('universite_id')
    classes = Classe.objects.filter(active=True)
    
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)

    selected_classe = None
    if classe_id:
        selected_classe = get_object_or_404(Classe, id=classe_id)

    if request.method == 'POST':
        try:
            prenom = request.POST.get('prenom')
            nom = request.POST.get('nom')
            email = request.POST.get('email')
            mot_de_passe = request.POST.get('mot_de_passe')
            classe_id_post = request.POST.get('classe')
            
            classe = get_object_or_404(Classe, id=classe_id_post)

            # Création ou récupération de l'utilisateur
            user_obj, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'role': 'ETUDIANT',
                    'first_name': prenom,
                    'last_name': nom
                }
            )
            
            if created:
                user_obj.set_password(mot_de_passe)
                user_obj.save()
            else:
                if user_obj.role != 'ETUDIANT':
                    messages.error(request, "Cet email est déjà utilisé par un non-étudiant")
                    return render(request, 'etudiant/etudiant_form.html', {
                        'classes': classes,
                        'selected_classe': selected_classe
                    })

            # Création de l'étudiant
            etudiant = Etudiant.objects.create(
                user=user_obj,
                prenom=prenom,
                nom=nom,
                classe=classe
            )

            messages.success(request, f"Étudiant {prenom} {nom} créé avec succès ✅")
            
            if classe_id:
                return redirect('etudiant_list_classe', classe_id=classe.id)
            return redirect('etudiant_list')
            
        except Exception as e:
            messages.error(request, f"Erreur lors de la création: {str(e)}")

    return render(request, 'etudiant/etudiant_form.html', {
        'classes': classes,
        'selected_classe': selected_classe
    })

def etudiant_update(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    etudiant = get_object_or_404(Etudiant, pk=pk)
    universite_id = request.session.get('universite_id')
    
    # Filtrer les classes par université
    classes = Classe.objects.filter(active=True).select_related('filiere__annexe', 'annee')
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)

    if request.method == 'POST':
        etudiant.prenom = request.POST.get('prenom')
        etudiant.nom = request.POST.get('nom')
        etudiant.classe = get_object_or_404(Classe, id=request.POST.get('classe'))
        etudiant.save()
        
        # Mettre à jour aussi le User associé
        if hasattr(etudiant, 'user'):
            etudiant.user.first_name = request.POST.get('prenom')
            etudiant.user.last_name = request.POST.get('nom')
            etudiant.user.save()
        
        messages.success(request, f"L'étudiant {etudiant.prenom} {etudiant.nom} a été mis à jour avec succès.")
        return redirect('etudiant_list')

    return render(request, 'etudiant/etudiant_form.html', {
        'etudiant': etudiant, 
        'classes': classes
    })

def etudiant_delete(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')

    etudiant = get_object_or_404(Etudiant, pk=pk)
    etudiant.soft_delete()
    messages.success(request, f"L'étudiant {etudiant.prenom} {etudiant.nom} a été désactivé avec succès ✅")
    return redirect('etudiant_list')

def etudiant_archives(request):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    universite_id = request.session.get('universite_id')
    etudiants = Etudiant.objects.filter(actif=False).select_related(
        'classe__filiere__annexe__universite',
        'classe__annee',
        'user'
    )
    
    if universite_id:
        etudiants = etudiants.filter(classe__filiere__annexe__universite_id=universite_id)
    
    return render(request, 'etudiant/etudiant_archives.html', {'etudiants': etudiants})

def etudiant_restore(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    etudiant = get_object_or_404(Etudiant, pk=pk)
    etudiant.restore()
    messages.success(request, f"L'étudiant {etudiant.prenom} {etudiant.nom} a été restauré avec succès ✅")
    return redirect('etudiant_list')

def toggle_etudiant_actif(request, pk):
    if request.user.role != "PROFESSEUR":
        return JsonResponse({'success': False, 'message': "Accès refusé"}, status=403)
    
    etudiant = get_object_or_404(Etudiant, pk=pk)
    etudiant.actif = not etudiant.actif
    etudiant.save()
    return JsonResponse({'success': True, 'actif': etudiant.actif})

def classe_list_for_etudiants(request):
    user = request.user
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    universite = None
    annee = None
    annexe = None

    # Charger seulement les classes actives
    classes = Classe.objects.filter(active=True).select_related(
        'filiere__annexe__universite', 
        'annee',
        'filiere'
    )

    # Filtrage par rôle et université
    if user.role == "PROFESSEUR":
        if universite_id:
            universite = get_object_or_404(Universite, id=universite_id)
            classes = classes.filter(filiere__annexe__universite_id=universite_id)
        
        if annee_id:
            annee = get_object_or_404(AnneeAcademique, id=annee_id)
            classes = classes.filter(annee_id=annee_id)
        
        if annexe_id:
            annexe = get_object_or_404(Annexe, id=annexe_id)
            classes = classes.filter(filiere__annexe_id=annexe_id)
    
    # Pour les étudiants, montrer seulement leur classe
    elif user.role == "ETUDIANT":
        if hasattr(user, 'etudiant') and user.etudiant.classe:
            classes = classes.filter(id=user.etudiant.classe.id)
        else:
            classes = Classe.objects.none()

    # Dropdown filières - filtrées par université
    filieres_query = Filiere.objects.filter(active=True)
    if universite_id:
        filieres_query = filieres_query.filter(annexe__universite_id=universite_id)
    
    seen_filiere_noms = set()
    unique_filieres = []
    for f in filieres_query:
        if f.nom not in seen_filiere_noms:
            seen_filiere_noms.add(f.nom)
            unique_filieres.append(f)

    # Dropdown annexes - filtrées par université
    seen_annexes = set()
    unique_annexes = []
    for f in filieres_query:
        annexe_obj = f.annexe
        key = (annexe_obj.nom, annexe_obj.universite.id)
        if key not in seen_annexes:
            seen_annexes.add(key)
            unique_annexes.append(annexe_obj)

    # Dropdown années - filtrées par université
    annees_query = AnneeAcademique.objects.filter(active=True)
    if universite_id:
        annees_query = annees_query.filter(annexe__universite_id=universite_id)

    # Filtres GET
    filiere_id = request.GET.get('filiere')
    annexe_filter_id = request.GET.get('annexe')
    annee_filter_id = request.GET.get('annee')

    if filiere_id and filiere_id != "0":
        classes = classes.filter(filiere_id=int(filiere_id))
    if annexe_filter_id and annexe_filter_id != "0":
        classes = classes.filter(filiere__annexe_id=int(annexe_filter_id))
    if annee_filter_id and annee_filter_id != "0":
        classes = classes.filter(annee_id=int(annee_filter_id))

    return render(request, 'etudiant/classe_list.html', {
        'classes': classes,
        'universite': universite,
        'annee': annee,
        'annexe': annexe,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': annees_query,
    })
    
def designer_responsable(request, etudiant_id):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Accès refusé")
        return redirect('etudiant_list')
    
    etudiant = get_object_or_404(Etudiant, id=etudiant_id, actif=True)
    classe_id = etudiant.classe.id
    
    if request.method == 'POST':
        telephone = request.POST.get('telephone', '').strip()
        
        if not telephone:
            messages.error(request, "Veuillez entrer un numéro de téléphone")
            return render(request, 'etudiant/designer_responsable.html', {
                'etudiant': etudiant
            })
        
        # Stocker l'ID et le téléphone dans la session
        request.session[f'responsable_classe_{classe_id}'] = (etudiant_id, telephone)
        request.session.modified = True
        
        messages.success(request, f"{etudiant.prenom} {etudiant.nom} a été désigné comme responsable de classe ✅")
        return redirect('etudiant_list_classe', classe_id=classe_id)
    
    return render(request, 'etudiant/designer_responsable.html', {
        'etudiant': etudiant
    })

def retirer_responsable(request, classe_id):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Accès refusé")
        return redirect('etudiant_list')
    
    # Retirer le responsable de la session
    if f'responsable_classe_{classe_id}' in request.session:
        del request.session[f'responsable_classe_{classe_id}']
        request.session.modified = True
        messages.success(request, "Le responsable de classe a été retiré ✅")
    else:
        messages.info(request, "Aucun responsable n'était désigné")
    
    return redirect('etudiant_list_classe', classe_id=classe_id)


def migrer_responsables(request):
    """Fonction utilitaire pour migrer les anciens responsables vers le nouveau format"""
    if request.user.role != "PROFESSEUR":
        return JsonResponse({'success': False, 'message': "Accès refusé"})
    
    # Parcourir toutes les clés de session
    migrated_count = 0
    for key in list(request.session.keys()):
        if key.startswith('responsable_classe_'):
            responsable_data = request.session[key]
            
            # Si c'est un int (ancien format), le convertir en tuple
            if isinstance(responsable_data, int):
                request.session[key] = (responsable_data, "Non défini")
                migrated_count += 1
    
    messages.success(request, f"{migrated_count} responsables migrés vers le nouveau format")
    return redirect('etudiant_list')


def nettoyer_session_responsables(request):
    """Nettoyer toutes les données corrompues des responsables"""
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Accès refusé")
        return redirect('etudiant_list')
    
    cleaned_count = 0
    # Parcourir toutes les clés de session
    for key in list(request.session.keys()):
        if key.startswith('responsable_classe_'):
            data = request.session[key]
            # Vérifier si les données sont corrompues
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                print(f"Nettoyage de la clé corrompue: {key} = {data}")
                del request.session[key]
                cleaned_count += 1
    
    messages.success(request, f"{cleaned_count} données corrompues nettoyées")
    return redirect('etudiant_list')

def etudiant_detail(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    
    # Vérification des permissions
    if request.user.role == "ETUDIANT" and request.user != etudiant.user:
        messages.error(request, "Accès refusé")
        return redirect('etudiant_list')
    
    return render(request, 'etudiant/etudiant_detail.html', {
        'etudiant': etudiant
    })