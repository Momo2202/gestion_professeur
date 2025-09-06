# universite_views.py
from django.shortcuts import render, redirect, get_object_or_404
from core.models import Universite
from django.contrib import messages
from django.core.exceptions import ValidationError

def universite_list(request):
    universites = Universite.objects.filter(active=True)
    
    # Statistiques
    total_universites = universites.count()
    
    return render(request, 'universite/universite_list.html', {
        'universites': universites,
        'total_universites': total_universites
    })

def universite_detail(request, pk):
    universite = get_object_or_404(Universite, pk=pk)
    return render(request, 'universite/universite_detail.html', {'universite': universite})

def universite_create(request):
    if request.method == 'POST':
        nom = request.POST.get('nom')
        adresse = request.POST.get('adresse')
        
        try:
            Universite.objects.create(nom=nom, adresse=adresse)
            messages.success(request, f"L'université '{nom}' a été créée avec succès ✅")
            return redirect('universite_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'universite/universite_form.html')
    
    return render(request, 'universite/universite_form.html')

def universite_update(request, pk):
    universite = get_object_or_404(Universite, pk=pk)
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        adresse = request.POST.get('adresse')
        
        try:
            universite.nom = nom
            universite.adresse = adresse
            universite.save()
            
            messages.success(request, f"L'université '{universite.nom}' a été mise à jour avec succès ✅")
            return redirect('universite_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'universite/universite_form.html', {'universite': universite})
    
    return render(request, 'universite/universite_form.html', {'universite': universite})

def universite_delete(request, pk):
    universite = get_object_or_404(Universite, pk=pk)
    nom = universite.nom
    universite.soft_delete()
    messages.success(request, f"L'université '{nom}' a été désactivée avec succès ✅")
    return redirect('universite_list')

def universite_archives(request):
    universites = Universite.objects.filter(active=False)
    
    # Statistiques pour les archives
    total_archives = universites.count()
    
    return render(request, 'universite/universite_archives.html', {
        'universites': universites,
        'total_archives': total_archives
    })

def universite_restore(request, pk):
    universite = get_object_or_404(Universite, pk=pk)
    
    try:
        universite.restore()
        messages.success(request, f"L'université '{universite.nom}' a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('universite_archives')