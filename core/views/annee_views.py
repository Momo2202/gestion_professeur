# annee_views.py
from django.shortcuts import render, redirect, get_object_or_404
from core.models import AnneeAcademique, Universite
from django.contrib import messages
from django.core.exceptions import ValidationError
from core.models.annexe_model import Annexe

def annee_list(request):
    # Afficher seulement les années actives
    annees = AnneeAcademique.objects.filter(active=True).select_related('annexe__universite')
    
    # Statistiques
    total_annees = annees.count()
    
    return render(request, 'annee/annee_list.html', {
        'annees': annees,
        'total_annees': total_annees
    })

def annee_detail(request, pk):
    annee = get_object_or_404(AnneeAcademique, pk=pk)
    return render(request, 'annee/annee_detail.html', {'annee': annee})

def annee_create(request):
    annexes = Annexe.objects.all()
    
    if request.method == 'POST':
        libelle = request.POST.get('libelle')
        date_debut = request.POST.get('date_debut')
        annexe_id = request.POST.get('annexe')
        active = request.POST.get('active') == 'on'
        
        try:
            annexe = Annexe.objects.get(id=annexe_id)
            annee = AnneeAcademique.objects.create(
                libelle=libelle,
                date_debut=date_debut,
                annexe=annexe,
                active=active
            )
            messages.success(request, f"L'année académique '{libelle}' a été créée avec succès ✅")
            return redirect('annee_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'annee/annee_form.html', {'annexes': annexes})
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            return render(request, 'annee/annee_form.html', {'annexes': annexes})
    
    return render(request, 'annee/annee_form.html', {'annexes': annexes})

def annee_update(request, pk):
    annee = get_object_or_404(AnneeAcademique, pk=pk)
    annexes = Annexe.objects.all()
    
    if request.method == 'POST':
        libelle = request.POST.get('libelle')
        date_debut = request.POST.get('date_debut')
        annexe_id = request.POST.get('annexe')
        active = request.POST.get('active') == 'on'
        
        try:
            annexe = Annexe.objects.get(id=annexe_id)
            annee.libelle = libelle
            annee.date_debut = date_debut
            annee.annexe = annexe
            annee.active = active
            annee.save()
            
            messages.success(request, f"L'année académique '{annee.libelle}' a été mise à jour avec succès ✅")
            return redirect('annee_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'annee/annee_form.html', {
                'annee': annee,
                'annexes': annexes
            })
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            return render(request, 'annee/annee_form.html', {
                'annee': annee,
                'annexes': annexes
            })
    
    return render(request, 'annee/annee_form.html', {
        'annee': annee,
        'annexes': annexes
    })

def annee_delete(request, pk):
    annee = get_object_or_404(AnneeAcademique, pk=pk)
    nom = annee.libelle
    annee.soft_delete()
    messages.success(request, f"L'année académique '{nom}' a été désactivée avec succès ✅")
    return redirect('annee_list')

def annee_archives(request):
    """Afficher les années académiques désactivées"""
    annees = AnneeAcademique.objects.filter(active=False).select_related('annexe__universite')
    
    # Statistiques pour les archives
    total_archives = annees.count()
    
    return render(request, 'annee/annee_archives.html', {
        'annees': annees,
        'total_archives': total_archives
    })

def annee_restore(request, pk):
    """Restaurer une année académique désactivée"""
    annee = get_object_or_404(AnneeAcademique, pk=pk)
    
    try:
        annee.restore()
        messages.success(request, f"L'année académique '{annee.libelle}' a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('annee_archives')