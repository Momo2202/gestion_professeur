from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from core.models import Classe, ProgrammationCours, Ressource
from core.models.annee_model import AnneeAcademique
from core.models.universite_model import Universite
from core.models.annexe_model import Annexe

# Liste des classes avec leurs ressources
def classes_et_ressources(request):
    user = request.user
    classe_id = request.session.get('classe_id')
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    universite = None
    annee = None
    annexe = None

    classes = Classe.objects.prefetch_related(
        'programmationcours_set__ressources'
    ).select_related('filiere__annexe__universite', 'annee').all()

    # Filtrage selon le rôle
    if user.role == "ETUDIANT" and classe_id:
        classes = classes.filter(id=classe_id)
    elif user.role == "PROFESSEUR":
        # Filtrage par université (niveau 1)
        if universite_id:
            universite = get_object_or_404(Universite, id=universite_id)
            classes = classes.filter(filiere__annexe__universite_id=universite_id)
        
        # Filtrage par année académique (niveau 2)
        if annee_id:
            annee = get_object_or_404(AnneeAcademique, id=annee_id)
            classes = classes.filter(annee_id=annee_id)  # Correction
        
        # Filtrage par annexe (niveau 3)
        if annexe_id:
            annexe = get_object_or_404(Annexe, id=annexe_id)
            classes = classes.filter(filiere__annexe_id=annexe_id)

    # Dropdown filières (uniques par nom) - filtrées par université et annexe
    seen_filiere_noms = set()
    unique_filieres = []
    for c in classes:
        if c.filiere.nom not in seen_filiere_noms:
            seen_filiere_noms.add(c.filiere.nom)
            unique_filieres.append(c.filiere)

    # Dropdown annexes (uniques par nom + université) - filtrées par université
    seen_annexes = set()
    unique_annexes = []
    for c in classes:
        annexe_obj = c.filiere.annexe
        key = (annexe_obj.nom, annexe_obj.universite.id)
        if key not in seen_annexes:
            seen_annexes.add(key)
            unique_annexes.append(annexe_obj)

    # Dropdown années - filtrées par université
    seen_annees = set()
    unique_annees = []
    for c in classes:
        if c.annee.id not in seen_annees:
            seen_annees.add(c.annee.id)
            unique_annees.append(c.annee)

    # Récupérer les filtres GET
    filiere_id = request.GET.get('filiere')
    annexe_filter_id = request.GET.get('annexe')
    annee_id = request.GET.get('annee')

    if filiere_id and filiere_id != "0":
        classes = classes.filter(filiere_id=int(filiere_id))
    if annexe_filter_id and annexe_filter_id != "0":
        classes = classes.filter(filiere__annexe_id=int(annexe_filter_id))
    if annee_id and annee_id != "0":
        classes = classes.filter(annee_id=int(annee_id))

    return render(request, 'ressource/classes_et_ressources.html', {
        'classes': classes,
        'universite': universite,
        'annee': annee,
        'annexe': annexe,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': unique_annees,
    })


# Création d'une ressource
def ressource_create(request, programmation_id=None):
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    programmations = ProgrammationCours.objects.select_related('cours', 'classe__filiere__annexe')
    if universite_id:
        programmations = programmations.filter(classe__filiere__annexe__universite_id=universite_id)
    if annexe_id:
        programmations = programmations.filter(classe__filiere__annexe_id=annexe_id)

    # Si programmation_id est fourni, on pré-sélectionne cette programmation
    preselected_programmation = None
    if programmation_id:
        preselected_programmation = get_object_or_404(ProgrammationCours, id=programmation_id)

    if request.method == 'POST':
        type_fichier = request.POST.get('type_fichier')
        fichiers = request.FILES.getlist('fichiers')
        prog_selected = get_object_or_404(ProgrammationCours, id=request.POST.get('programmation'))

        for f in fichiers:
            Ressource.objects.create(
                programmation=prog_selected,
                type_fichier=type_fichier,
                fichier=f
            )

        messages.success(request, f"{len(fichiers)} fichier(s) ajouté(s) avec succès à la programmation '{prog_selected.cours.titre}'.")
        return redirect('classes_et_ressources')

    return render(request, 'ressource/ressource_form.html', {'programmations': programmations,'preselected_programmation': preselected_programmation})


# Mise à jour d'une ressource
def ressource_update(request, pk):
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    ressource = get_object_or_404(Ressource, pk=pk)
    
    # Filtrer les programmations par université et annexe
    programmations = ProgrammationCours.objects.select_related('cours', 'classe__filiere__annexe')
    
    if universite_id:
        programmations = programmations.filter(classe__filiere__annexe__universite_id=universite_id)
    
    if annexe_id:
        programmations = programmations.filter(classe__filiere__annexe_id=annexe_id)

    if request.method == 'POST':
        ressource.type_fichier = request.POST.get('type_fichier')
        fichier = request.FILES.get('fichier')
        if fichier:
            ressource.fichier = fichier
        ressource.programmation = get_object_or_404(ProgrammationCours, id=request.POST.get('programmation'))
        ressource.save()

        messages.success(request, f"La ressource a été mise à jour avec succès.")
        return redirect('classes_et_ressources')

    return render(request, 'ressource/ressource_form.html', {'ressource': ressource, 'programmations': programmations})


# Suppression d'une ressource
def ressource_delete(request, pk):
    ressource = get_object_or_404(Ressource, pk=pk)
    prog_id = ressource.programmation.id
    ressource.delete()
    messages.success(request, "La ressource a été supprimée avec succès.")
    return redirect('ressources_par_programmation', programmation_id=prog_id)


# Liste des ressources d'une programmation
def ressources_par_programmation(request, programmation_id):
    programmation = get_object_or_404(ProgrammationCours, id=programmation_id)
    ressources = programmation.ressources.all()
    return render(request, 'ressource/ressources_par_programmation.html', {
        'programmation': programmation,
        'ressources': ressources
    })
    
def ressource_detail(request, pk):
    """Détails d'une ressource spécifique"""
    ressource = get_object_or_404(Ressource.objects.select_related(
        'programmation__cours',
        'programmation__classe__filiere__annexe__universite'
    ), pk=pk)
    
    return render(request, 'ressource/ressource_detail.html', {
        'ressource': ressource
    })