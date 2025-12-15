"""
Monitor de Código Google con Webhook
Aloja este código en GitHub y llámalo desde cualquier servicio de automatización
"""

import requests
import json
from datetime import datetime
from typing import Dict, List

class GoogleCodeMonitor:
    def __init__(self, webhook_url: str = None):
        """
        Inicializa el monitor
        webhook_url: URL donde enviar notificaciones (Slack, Discord, etc)
        """
        self.webhook_url = webhook_url
        self.timestamp = datetime.now().isoformat()
    
    def verificar_codigo(self, url_sitio: str, codigos: Dict[str, str]) -> Dict:
        """
        Verifica si los códigos de Google están presentes en el sitio
        
        Args:
            url_sitio: URL del sitio a verificar (ej: https://mitienda.com)
            codigos: Dict con los códigos a buscar
                    Ej: {'GA4': 'G-XXXXXXXXXX', 'GTM': 'GTM-XXXXXX'}
        
        Returns:
            Dict con resultados de la verificación
        """
        resultados = {
            'timestamp': self.timestamp,
            'url': url_sitio,
            'codigos_verificados': {},
            'todos_presentes': True,
            'alertas': []
        }
        
        try:
            # Obtener el HTML del sitio
            response = requests.get(url_sitio, timeout=10)
            html = response.text.lower()
            
            for nombre, codigo in codigos.items():
                presente = codigo.lower() in html
                resultados['codigos_verificados'][nombre] = {
                    'codigo': codigo,
                    'presente': presente,
                    'timestamp': self.timestamp
                }
                
                # Si no está presente, agregar alerta
                if not presente:
                    resultados['todos_presentes'] = False
                    resultados['alertas'].append(
                        f"⚠️ ALERTA: El código {nombre} ({codigo}) NO se encontró"
                    )
        
        except requests.exceptions.RequestException as e:
            resultados['error'] = f"Error al acceder al sitio: {str(e)}"
            resultados['todos_presentes'] = False
        
        return resultados
    
    def enviar_notificacion_slack(self, mensaje: Dict, webhook_slack: str):
        """
        Envía notificación a Slack
        webhook_slack: Tu URL de webhook de Slack
        """
        try:
            color = "good" if mensaje['todos_presentes'] else "danger"
            
            payload = {
                "attachments": [{
                    "color": color,
                    "title": "🔍 Verificación de Códigos Google",
                    "text": f"Sitio: {mensaje['url']}",
                    "fields": [
                        {
                            "title": "Estado General",
                            "value": "✅ Todos presentes" if mensaje['todos_presentes'] else "❌ Faltan códigos",
                            "short": True
                        },
                        {
                            "title": "Hora de verificación",
                            "value": mensaje['timestamp'],
                            "short": True
                        }
                    ]
                }]
            }
            
            # Agregar detalles de cada código
            for nombre, datos in mensaje['codigos_verificados'].items():
                status = "✅" if datos['presente'] else "❌"
                payload['attachments'][0]['fields'].append({
                    "title": nombre,
                    "value": f"{status} {datos['codigo']}",
                    "short": True
                })
            
            # Agregar alertas si existen
            if mensaje['alertas']:
                payload['attachments'][0]['fields'].append({
                    "title": "Alertas",
                    "value": "\n".join(mensaje['alertas']),
                    "short": False
                })
            
            requests.post(webhook_slack, json=payload)
        except Exception as e:
            print(f"Error al enviar a Slack: {e}")
    
    def enviar_notificacion_discord(self, mensaje: Dict, webhook_discord: str):
        """
        Envía notificación a Discord
        webhook_discord: Tu URL de webhook de Discord
        """
        try:
            color = 65280 if mensaje['todos_presentes'] else 16711680  # Verde o Rojo
            
            embed = {
                "title": "🔍 Verificación de Códigos Google",
                "description": f"**Sitio:** {mensaje['url']}",
                "color": color,
                "fields": [
                    {
                        "name": "Estado General",
                        "value": "✅ Todos presentes" if mensaje['todos_presentes'] else "❌ Faltan códigos",
                        "inline": True
                    },
                    {
                        "name": "Hora",
                        "value": mensaje['timestamp'],
                        "inline": True
                    }
                ]
            }
            
            # Detalles de códigos
            detalles = ""
            for nombre, datos in mensaje['codigos_verificados'].items():
                status = "✅" if datos['presente'] else "❌"
                detalles += f"{status} **{nombre}:** `{datos['codigo']}`\n"
            
            embed['fields'].append({
                "name": "Códigos",
                "value": detalles,
                "inline": False
            })
            
            # Alertas
            if mensaje['alertas']:
                embed['fields'].append({
                    "name": "⚠️ Alertas",
                    "value": "\n".join(mensaje['alertas']),
                    "inline": False
                })
            
            requests.post(webhook_discord, json={"embeds": [embed]})
        except Exception as e:
            print(f"Error al enviar a Discord: {e}")
    
    def procesar_verificacion(self, url_sitio: str, codigos: Dict[str, str], 
                            notificaciones: Dict = None) -> Dict:
        """
        Verifica y envía notificaciones
        """
        # Verificar códigos
        resultado = self.verificar_codigo(url_sitio, codigos)
        
        # Enviar notificaciones
        if notificaciones:
            if 'slack' in notificaciones and notificaciones['slack']:
                self.enviar_notificacion_slack(resultado, notificaciones['slack'])
            
            if 'discord' in notificaciones and notificaciones['discord']:
                self.enviar_notificacion_discord(resultado, notificaciones['discord'])
        
        return resultado
