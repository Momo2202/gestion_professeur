from django.core.mail import EmailMessage
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, FileResponse
from django.conf import settings
import os
from core.models.message_model import Message, PieceJointe
from core.views.etudiant_views import User


@login_required
def boite_reception(request):
    message_list = Message.objects.filter(destinataire=request.user).order_by('-date_envoi')
    paginator = Paginator(message_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'messagerie/boite_reception.html', {
        'page_obj': page_obj,
        'non_lus_count': Message.objects.filter(destinataire=request.user, lu=False).count()
    })

@login_required
def messages_envoyes(request):
    message_list = Message.objects.filter(expediteur=request.user).order_by('-date_envoi')
    paginator = Paginator(message_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'messagerie/messages_envoyes.html', {
        'page_obj': page_obj
    })

@login_required
def lire_message(request, message_id):
    message = get_object_or_404(Message, id=message_id)
    
    # Vérifier que l'utilisateur est bien le destinataire ou l'expéditeur
    if message.destinataire != request.user and message.expediteur != request.user:
        return HttpResponseForbidden("Vous n'avez pas accès à ce message.")
    
    # Marquer comme lu si c'est le destinataire qui consulte
    if message.destinataire == request.user and not message.lu:
        message.marquer_comme_lu()
    
    return render(request, 'messagerie/lire_message.html', {
        'message': message,
        'pieces_jointes': message.get_pieces_jointes()
    })

@login_required
@login_required
def envoyer_message(request):
    if request.method == 'POST':
        # Récupérer les données du formulaire
        type_envoi = request.POST.get('type_envoi', 'individuel')
        destinataire_id = request.POST.get('destinataire')
        email_externe = request.POST.get('email_externe', '').strip()
        sujet = request.POST.get('sujet')
        contenu = request.POST.get('contenu')
        fichiers = request.FILES.getlist('pieces_jointes')
        
        # Validation basique
        if not sujet or not contenu:
            messages.error(request, 'Veuillez remplir le sujet et le message.')
            return redirect('envoyer_message')
        
        # Vérification selon le type d'envoi
        if type_envoi == 'individuel':
            # Vérifier qu'au moins un destinataire est sélectionné
            if not destinataire_id and not email_externe:
                messages.error(request, 'Veuillez sélectionner un destinataire ou saisir une adresse email.')
                return redirect('envoyer_message')
            
            destinataires = []
            destinataire = None
            
            # Traitement du destinataire interne
            if destinataire_id:
                try:
                    destinataire = User.objects.get(id=destinataire_id)
                    destinataires.append(destinataire.email)
                except User.DoesNotExist:
                    messages.error(request, 'Destinataire invalide.')
                    return redirect('envoyer_message')
            
            # Utiliser l'email externe si fourni
            if email_externe:
                destinataires.append(email_externe)
            
            # Créer le message dans la base de données seulement si c'est un utilisateur interne
            nouveau_message = None
            if destinataire:
                nouveau_message = Message.objects.create(
                    expediteur=request.user,
                    destinataire=destinataire,
                    sujet=sujet,
                    contenu=contenu
                )
                
                # Gérer les pièces jointes pour le message interne
                for fichier in fichiers:
                    if fichier.size > 10 * 1024 * 1024:  # 10MB limit
                        messages.warning(request, f"Le fichier {fichier.name} est trop volumineux et n'a pas été ajouté.")
                        continue
                    
                    PieceJointe.objects.create(
                        message=nouveau_message,
                        fichier=fichier
                    )
            
            # Envoyer l'email
            try:
                email = EmailMessage(
                    subject=f"Message de {request.user.get_full_name() or request.user.username}: {sujet}",
                    body=contenu,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=destinataires,
                )
                
                # Ajouter les pièces jointes à l'email
                for fichier in fichiers:
                    if fichier.size <= 10 * 1024 * 1024:  # 10MB limit
                        email.attach(fichier.name, fichier.read(), fichier.content_type)
                
                email.send()
                messages.success(request, f'Message envoyé avec succès à {", ".join(destinataires)}!')
                
            except Exception as e:
                messages.warning(request, f"Le message a été enregistré mais l'envoi par email a échoué: {str(e)}")
        
        else:  # Envoi à tous les utilisateurs
            # Récupérer tous les utilisateurs (sauf l'expéditeur)
            tous_utilisateurs = User.objects.exclude(id=request.user.id)
            emails = [user.email for user in tous_utilisateurs if user.email]
            
            if not emails:
                messages.error(request, "Aucun utilisateur trouvé pour l'envoi massif.")
                return redirect('envoyer_message')
            
            # Envoyer l'email à tous les utilisateurs
            try:
                email = EmailMessage(
                    subject=f"Message de {request.user.get_full_name() or request.user.username}: {sujet}",
                    body=contenu,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    bcc=emails,  # Utiliser BCC pour cacher les adresses des autres destinataires
                )
                
                # Ajouter les pièces jointes à l'email
                for fichier in fichiers:
                    if fichier.size <= 10 * 1024 * 1024:  # 10MB limit
                        email.attach(fichier.name, fichier.read(), fichier.content_type)
                
                email.send()
                messages.success(request, f'Message envoyé avec succès à {len(emails)} utilisateurs!')
                
            except Exception as e:
                messages.error(request, f"Erreur lors de l'envoi massif: {str(e)}")
        
        return redirect('boite_reception')
    
    # GET request - afficher le formulaire
    users = User.objects.exclude(id=request.user.id).order_by('first_name', 'last_name')
    total_users = User.objects.exclude(id=request.user.id).count()
    
    return render(request, 'messagerie/envoyer_message.html', {
        'users': users,
        'total_users': total_users
    })
    
    # GET request - afficher le formulaire
    users = User.objects.exclude(id=request.user.id).order_by('first_name', 'last_name')
    return render(request, 'messagerie/envoyer_message.html', {
        'users': users
    })

@login_required
def supprimer_message(request, message_id):
    message = get_object_or_404(Message, id=message_id, destinataire=request.user)
    
    if request.method == 'POST':
        message.delete()
        messages.success(request, 'Message supprimé avec succès!')
        return redirect('boite_reception')
    
    return render(request, 'messagerie/supprimer_message.html', {
        'message': message
    })

@login_required
def telecharger_piece_jointe(request, piece_jointe_id):
    piece_jointe = get_object_or_404(PieceJointe, id=piece_jointe_id)
    message = piece_jointe.message
    
    # Vérifier que l'utilisateur a accès à ce fichier
    if message.destinataire != request.user and message.expediteur != request.user:
        return HttpResponseForbidden("Vous n'avez pas accès à ce fichier.")
    
    # Servir le fichier
    response = FileResponse(piece_jointe.fichier)
    response['Content-Disposition'] = f'attachment; filename="{os.path.basename(piece_jointe.fichier.name)}"'
    return response

@login_required
def repondre_message(request, message_id):
    message_original = get_object_or_404(Message, id=message_id)
    
    # Vérifier que l'utilisateur est bien le destinataire
    if message_original.destinataire != request.user:
        return HttpResponseForbidden("Vous ne pouvez pas répondre à ce message.")
    
    if request.method == 'POST':
        # Récupérer les données du formulaire
        contenu = request.POST.get('contenu')
        fichiers = request.FILES.getlist('pieces_jointes')
        
        if not contenu:
            messages.error(request, 'Veuillez saisir un message.')
            return redirect('repondre_message', message_id=message_id)
        
        # Créer le message de réponse dans la base
        nouveau_message = Message.objects.create(
            expediteur=request.user,
            destinataire=message_original.expediteur,
            sujet=f"Re: {message_original.sujet}",
            contenu=contenu
        )
        
        # Gérer les pièces jointes pour le message interne
        for fichier in fichiers:
            if fichier.size > 10 * 1024 * 1024:  # 10MB limit
                messages.warning(request, f"Le fichier {fichier.name} est trop volumineux et n'a pas été ajouté.")
                continue
            
            PieceJointe.objects.create(
                message=nouveau_message,
                fichier=fichier
            )
        
        # ENVOYER LA RÉPONSE PAR EMAIL
        try:
            # Préparer l'email
            email = EmailMessage(
                subject=f"Re: {message_original.sujet}",
                body=contenu,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[message_original.expediteur.email],
            )
            
            # Ajouter les pièces jointes à l'email
            for fichier in fichiers:
                if fichier.size <= 10 * 1024 * 1024:  # 10MB limit
                    email.attach(fichier.name, fichier.read(), fichier.content_type)
            
            # Envoyer l'email
            email.send()
            
            messages.success(request, f'Réponse envoyée avec succès à {message_original.expediteur.email}!')
            
        except Exception as e:
            messages.warning(request, f"La réponse a été enregistrée mais l'envoi par email a échoué: {str(e)}")
        
        return redirect('boite_reception')
    
    # Pré-remplir le formulaire de réponse
    users = User.objects.exclude(id=request.user.id).order_by('first_name', 'last_name')
    return render(request, 'messagerie/repondre_message.html', {
        'message_original': message_original,
        'users': users
    })