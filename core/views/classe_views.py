# classe_views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.exceptions import ValidationError
from core.models.classe_model import Classe
from core.models.filiere_model import Filiere
from core.models.annee_model import AnneeAcademique
from core.models.universite_model import Universite
from core.models.annexe_model import Annexe

def classe_list(request):
    # Récupérer les classes actives avec les relations
    classes = Classe.objects.filter(active=True).select_related(
        'filiere__annexe__universite', 'annee'
    )
    
    # Statistiques
    total_classes = classes.count()
    
    # Filtrage par université si nécessaire
    user = request.user
    universite_id = request.session.get('universite_id')
    if user.role == "PROFESSEUR" and universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
        total_classes = classes.count()
    
    return render(request, 'classe/classe_list.html', {
        'classes': classes,
        'total_classes': total_classes
    })

def classe_detail(request, pk):
    classe = get_object_or_404(Classe, pk=pk)
    return render(request, 'classe/classe_detail.html', {'classe': classe})

def classe_create(request):
    if request.method == 'POST':
        nom = request.POST.get('nom')
        filiere_id = request.POST.get('filiere')
        annee_id = request.POST.get('annee')
        
        try:
            filiere = get_object_or_404(Filiere, id=filiere_id)
            annee = get_object_or_404(AnneeAcademique, id=annee_id)
            
            Classe.objects.create(nom=nom, filiere=filiere, annee=annee)
            messages.success(request, f"La classe '{nom}' a été créée avec succès ✅")
            return redirect('classe_list')
        except ValidationError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
    
    # Récupérer les filières et années actives
    filieres = Filiere.objects.filter(active=True)
    annees = AnneeAcademique.objects.filter(active=True)
    
    return render(request, 'classe/classe_form.html', {
        'filieres': filieres,
        'annees': annees
    })

def classe_update(request, pk):
    classe = get_object_or_404(Classe, pk=pk)
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        filiere_id = request.POST.get('filiere')
        annee_id = request.POST.get('annee')
        
        try:
            filiere = get_object_or_404(Filiere, id=filiere_id)
            annee = get_object_or_404(AnneeAcademique, id=annee_id)
            
            classe.nom = nom
            classe.filiere = filiere
            classe.annee = annee
            classe.save()
            
            messages.success(request, f"La classe '{classe.nom}' a été mise à jour avec succès ✅")
            return redirect('classe_list')
        except ValidationError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
    
    # Récupérer les filières et années actives
    filieres = Filiere.objects.filter(active=True)
    annees = AnneeAcademique.objects.filter(active=True)
    
    return render(request, 'classe/classe_form.html', {
        'classe': classe,
        'filieres': filieres,
        'annees': annees
    })

def classe_delete(request, pk):
    classe = get_object_or_404(Classe, pk=pk)
    nom = classe.nom
    classe.soft_delete()
    messages.success(request, f"La classe '{nom}' a été désactivée avec succès ✅")
    return redirect('classe_list')

def classe_archives(request):
    classes = Classe.objects.filter(active=False).select_related(
        'filiere__annexe__universite', 'annee'
    )
    
    # Filtrage par université si nécessaire
    user = request.user
    universite_id = request.session.get('universite_id')
    if user.role == "PROFESSEUR" and universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    
    # Statistiques pour les archives
    total_archives = classes.count()
    
    return render(request, 'classe/classe_archives.html', {
        'classes': classes,
        'total_archives': total_archives
    })

def classe_restore(request, pk):
    classe = get_object_or_404(Classe, pk=pk)
    
    try:
        classe.restore()
        messages.success(request, f"La classe '{classe.nom}' a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('classe_archives')