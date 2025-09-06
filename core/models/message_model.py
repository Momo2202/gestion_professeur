from django.db import models
from django.conf import settings
import os

class Message(models.Model):
    expediteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='messages_envoyes')
    destinataire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='messages_recus')
    sujet = models.CharField(max_length=200)
    contenu = models.TextField()
    date_envoi = models.DateTimeField(auto_now_add=True)
    lu = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-date_envoi']
    
    def __str__(self):
        return f"{self.sujet} - {self.expediteur} vers {self.destinataire}"
    
    def marquer_comme_lu(self):
        self.lu = True
        self.save()
    
    def get_pieces_jointes(self):
        return self.pieces_jointes.all()

class PieceJointe(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='pieces_jointes')
    fichier = models.FileField(upload_to='pieces_jointes/messages/')
    nom = models.CharField(max_length=255, blank=True)
    date_ajout = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date_ajout']
    
    def __str__(self):
        return self.nom or os.path.basename(self.fichier.name)
    
    def save(self, *args, **kwargs):
        if not self.nom:
            self.nom = os.path.basename(self.fichier.name)
        super().save(*args, **kwargs)
    
    def extension(self):
        return os.path.splitext(self.fichier.name)[1].lower()
    
    def est_image(self):
        extensions_images = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        return self.extension() in extensions_images
    
    def est_document(self):
        extensions_docs = ['.pdf', '.doc', '.docx', '.txt', '.rtf']
        return self.extension() in extensions_docs