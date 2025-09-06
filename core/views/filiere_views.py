# filiere_views.py
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError
from core.models import Filiere, Annexe
from core.models.annee_model import AnneeAcademique
from core.models.classe_model import Classe
from core.models.universite_model import Universite

def filiere_list(request):
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    universite = None
    annee = None
    annexe = None

    # Commencer avec toutes les filières actives
    filieres = Filiere.objects.filter(active=True).select_related('annexe__universite')

    # Filtrer par université si une université est sélectionnée
    if universite_id:
        universite = get_object_or_404(Universite, id=universite_id)
        filieres = filieres.filter(annexe__universite_id=universite_id)
    
    # Filtrer par année académique si une année est sélectionnée
    if annee_id:
        annee = get_object_or_404(AnneeAcademique, id=annee_id)
        filieres_avec_classes = Classe.objects.filter(
            annee_id=annee_id, active=True
        ).values_list('filiere_id', flat=True).distinct()
        filieres = filieres.filter(id__in=filieres_avec_classes)
    
    # Filtrer par annexe SEULEMENT si une annexe spécifique est sélectionnée
    # (annexe_id = 0 signifie "Toutes les annexes")
    if annexe_id and annexe_id != "0":  # Modification ici
        annexe = get_object_or_404(Annexe, id=annexe_id)
        filieres = filieres.filter(annexe_id=annexe_id)

    # Statistiques
    total_filieres = filieres.count()
    
    return render(request, 'filiere/filiere_list.html', {
        'filieres': filieres,
        'universite': universite,
        'annee': annee,
        'annexe': annexe,
        'total_filieres': total_filieres
    })

def filiere_detail(request, pk):
    filiere = get_object_or_404(Filiere, pk=pk)
    return render(request, 'filiere/filiere_detail.html', {'filiere': filiere})

def filiere_create(request):
    universite_id = request.session.get('universite_id')
    
    if universite_id:
        annexes = Annexe.objects.filter(universite_id=universite_id, active=True)
    else:
        annexes = Annexe.objects.filter(active=True)
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description')
        annexe_id = request.POST.get('annexe')
        
        try:
            annexe = get_object_or_404(Annexe, id=annexe_id)
            Filiere.objects.create(nom=nom, description=description, annexe=annexe)
            messages.success(request, f"La filière '{nom}' a été créée avec succès ✅")
            return redirect('filiere_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'filiere/filiere_form.html', {'annexes': annexes})
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            return render(request, 'filiere/filiere_form.html', {'annexes': annexes})
    
    return render(request, 'filiere/filiere_form.html', {'annexes': annexes})

def filiere_update(request, pk):
    filiere = get_object_or_404(Filiere, pk=pk)
    universite_id = request.session.get('universite_id')
    
    if universite_id:
        annexes = Annexe.objects.filter(universite_id=universite_id, active=True)
    else:
        annexes = Annexe.objects.filter(active=True)
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description')
        annexe_id = request.POST.get('annexe')
        
        try:
            annexe = get_object_or_404(Annexe, id=annexe_id)
            filiere.nom = nom
            filiere.description = description
            filiere.annexe = annexe
            filiere.save()
            
            messages.success(request, f"La filière '{filiere.nom}' a été mise à jour avec succès ✅")
            return redirect('filiere_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'filiere/filiere_form.html', {
                'filiere': filiere, 
                'annexes': annexes
            })
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            return render(request, 'filiere/filiere_form.html', {
                'filiere': filiere, 
                'annexes': annexes
            })
    
    return render(request, 'filiere/filiere_form.html', {
        'filiere': filiere, 
        'annexes': annexes
    })

def filiere_delete(request, pk):
    filiere = get_object_or_404(Filiere, pk=pk)
    nom = filiere.nom
    filiere.soft_delete()
    messages.success(request, f"La filière '{nom}' a été désactivée avec succès ✅")
    return redirect('filiere_list')

def filiere_archives(request):
    """Afficher les filières désactivées"""
    filieres = Filiere.objects.filter(active=False).select_related('annexe__universite')
    
    # Statistiques pour les archives
    total_archives = filieres.count()
    
    return render(request, 'filiere/filiere_archives.html', {
        'filieres': filieres,
        'total_archives': total_archives
    })

def filiere_restore(request, pk):
    """Restaurer une filière désactivée"""
    filiere = get_object_or_404(Filiere, pk=pk)
    
    try:
        filiere.restore()
        messages.success(request, f"La filière '{filiere.nom}' a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('filiere_archives')

def filieres_by_annee(request):
    annee_id = request.GET.get('annee_id')
    universite_id = request.session.get('universite_id')

    if not universite_id:
        filieres = Filiere.objects.filter(
            classe__annee_id=annee_id,
            active=True
        ).distinct()
    else:
        filieres = Filiere.objects.filter(
            classe__annee_id=annee_id,
            annexe__universite_id=universite_id,
            active=True
        ).distinct()

    data = []
    for f in filieres:
        data.append({
            'id': f.id,
            'nom': f.nom,
            'universite_nom': f.annexe.universite.nom,
            'universite_adresse': f.annexe.universite.adresse
        })

    return JsonResponse({'filieres': data})

def get_annees_by_universite(request, universite_id):
    if universite_id == 0:
        annees = AnneeAcademique.objects.filter(active=True).order_by('-date_debut')
    else:
        annees = AnneeAcademique.objects.filter(
            annexe__universite_id=universite_id,
            active=True
        ).order_by('-date_debut')
    
    data = [{'id': a.id, 'libelle': a.libelle} for a in annees]
    return JsonResponse(data, safe=False)