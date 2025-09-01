# notifications/alert_manager.py
"""
Sistema de gerenciamento de alertas e notificações
Suporta múltiplos canais: Email, SMS, Slack, Teams, WhatsApp Business
"""

import smtplib
import requests
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import asyncio
import aiohttp
from dataclasses import dataclass
from enum import Enum
import logging
import os
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class NotificationChannel(Enum):
    EMAIL = "email"
    SMS = "sms"
    SLACK = "slack"
    TEAMS = "teams"
    WHATSAPP = "whatsapp"
    WEBHOOK = "webhook"

@dataclass
class Alert:
    """Estrutura de um alerta"""
    id: str
    timestamp: datetime
    severity: AlertSeverity
    title: str
    message: str
    data: Dict[str, Any]
    forecast_date: Optional[datetime] = None
    impact_percentage: Optional[float] = None
    recommendations: List[str] = None
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'severity': self.severity.value,
            'title': self.title,
            'message': self.message,
            'data': self.data,
            'forecast_date': self.forecast_date.isoformat() if self.forecast_date else None,
            'impact_percentage': self.impact_percentage,
            'recommendations': self.recommendations or []
        }

class NotificationManager:
    """Gerenciador central de notificações"""
    
    def __init__(self, config_file='config/notifications.json'):
        self.config = self.load_config(config_file)
        self.channels = self.initialize_channels()
        self.alert_history = []
        self.rate_limits = {}
        
    def load_config(self, config_file):
        """Carrega configuração de notificações"""
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # Configuração padrão
            return {
                'email': {
                    'enabled': True,
                    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
                    'smtp_port': int(os.getenv('SMTP_PORT', 587)),
                    'username': os.getenv('EMAIL_USERNAME', ''),
                    'password': os.getenv('EMAIL_PASSWORD', ''),
                    'from_email': os.getenv('FROM_EMAIL', ''),
                    'to_emails': os.getenv('TO_EMAILS', '').split(',')
                },
                'slack': {
                    'enabled': False,
                    'webhook_url': os.getenv('SLACK_WEBHOOK_URL', ''),
                    'channel': os.getenv('SLACK_CHANNEL', '#alerts')
                },
                'teams': {
                    'enabled': False,
                    'webhook_url': os.getenv('TEAMS_WEBHOOK_URL', '')
                },
                'whatsapp': {
                    'enabled': False,
                    'api_url': os.getenv('WHATSAPP_API_URL', ''),
                    'token': os.getenv('WHATSAPP_TOKEN', ''),
                    'phone_numbers': os.getenv('WHATSAPP_PHONES', '').split(',')
                },
                'thresholds': {
                    'critical': {
                        'channels': ['email', 'slack', 'sms'],
                        'rate_limit_minutes': 15
                    },
                    'high': {
                        'channels': ['email', 'slack'],
                        'rate_limit_minutes': 30
                    },
                    'medium': {
                        'channels': ['email'],
                        'rate_limit_minutes': 60
                    },
                    'low': {
                        'channels': ['email'],
                        'rate_limit_minutes': 240
                    }
                }
            }
    
    def initialize_channels(self):
        """Inicializa canais de notificação"""
        channels = {}
        
        if self.config['email']['enabled']:
            channels['email'] = EmailNotifier(self.config['email'])
        
        if self.config['slack']['enabled']:
            channels['slack'] = SlackNotifier(self.config['slack'])
        
        if self.config['teams']['enabled']:
            channels['teams'] = TeamsNotifier(self.config['teams'])
        
        if self.config['whatsapp']['enabled']:
            channels['whatsapp'] = WhatsAppNotifier(self.config['whatsapp'])
        
        return channels
    
    def should_send_alert(self, alert: Alert) -> bool:
        """Verifica se deve enviar alerta baseado em rate limiting"""
        key = f"{alert.severity.value}_{alert.title}"
        
        if key in self.rate_limits:
            last_sent = self.rate_limits[key]
            rate_limit = self.config['thresholds'][alert.severity.value]['rate_limit_minutes']
            
            if datetime.now() - last_sent < timedelta(minutes=rate_limit):
                logger.info(f"Alert throttled: {key}")
                return False
        
        return True
    
    async def send_alert(self, alert: Alert):
        """Envia alerta para os canais apropriados"""
        if not self.should_send_alert(alert):
            return
        
        # Determinar canais baseado na severidade
        severity_config = self.config['thresholds'][alert.severity.value]
        channels_to_use = severity_config['channels']
        
        tasks = []
        for channel_name in channels_to_use:
            if channel_name in self.channels:
                channel = self.channels[channel_name]
                tasks.append(channel.send(alert))
        
        # Enviar para todos os canais em paralelo
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Atualizar rate limit
        key = f"{alert.severity.value}_{alert.title}"
        self.rate_limits[key] = datetime.now()
        
        # Adicionar ao histórico
        self.alert_history.append(alert)
        
        # Log resultados
        for channel_name, result in zip(channels_to_use, results):
            if isinstance(result, Exception):
                logger.error(f"Failed to send to {channel_name}: {result}")
            else:
                logger.info(f"Alert sent to {channel_name}: {alert.title}")
        
        return results
    
    def get_alert_summary(self, hours=24) -> Dict:
        """Retorna sumário de alertas nas últimas horas"""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent_alerts = [a for a in self.alert_history if a.timestamp > cutoff]
        
        summary = {
            'total': len(recent_alerts),
            'by_severity': {},
            'recent': []
        }
        
        for severity in AlertSeverity:
            summary['by_severity'][severity.value] = len(
                [a for a in recent_alerts if a.severity == severity]
            )
        
        summary['recent'] = [a.to_dict() for a in recent_alerts[-10:]]
        
        return summary

class EmailNotifier:
    """Notificador por Email"""
    
    def __init__(self, config):
        self.config = config
    
    async def send(self, alert: Alert):
        """Envia alerta por email"""
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[{alert.severity.value.upper()}] {alert.title}"
            msg['From'] = self.config['from_email']
            msg['To'] = ', '.join(self.config['to_emails'])
            
            # Criar corpo do email em HTML
            html_body = self.create_html_body(alert)
            msg.attach(MIMEText(html_body, 'html'))
            
            # Enviar email
            with smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port']) as server:
                server.starttls()
                server.login(self.config['username'], self.config['password'])
                server.send_message(msg)
            
            return True
        except Exception as e:
            logger.error(f"Email send failed: {e}")
            raise
    
    def create_html_body(self, alert: Alert) -> str:
        """Cria corpo HTML do email"""
        severity_colors = {
            'critical': '#dc2626',
            'high': '#f59e0b',
            'medium': '#3b82f6',
            'low': '#10b981'
        }
        
        recommendations_html = ''
        if alert.recommendations:
            recommendations_html = '<h3>Recomendações:</h3><ul>'
            for rec in alert.recommendations:
                recommendations_html += f'<li>{rec}</li>'
            recommendations_html += '</ul>'
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <div style="background-color: {severity_colors.get(alert.severity.value, '#gray')}; 
                        color: white; padding: 15px; border-radius: 5px;">
                <h2>{alert.title}</h2>
            </div>
            
            <div style="margin-top: 20px;">
                <p><strong>Data/Hora:</strong> {alert.timestamp.strftime('%d/%m/%Y %H:%M')}</p>
                <p><strong>Severidade:</strong> {alert.severity.value.upper()}</p>
                
                {f'<p><strong>Data da Previsão:</strong> {alert.forecast_date.strftime("%d/%m/%Y")}</p>' 
                 if alert.forecast_date else ''}
                
                {f'<p><strong>Impacto Esperado:</strong> {alert.impact_percentage:.1f}%</p>' 
                 if alert.impact_percentage else ''}
                
                <div style="background-color: #f3f4f6; padding: 15px; border-radius: 5px; 
                           margin: 20px 0;">
                    <p>{alert.message}</p>
                </div>
                
                {recommendations_html}
                
                <h3>Dados Adicionais:</h3>
                <pre style="background-color: #f9fafb; padding: 10px; border-radius: 5px;">
{json.dumps(alert.data, indent=2)}
                </pre>
            </div>
            
            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e5e7eb; 
                       color: #6b7280; font-size: 12px;">
                <p>Este é um alerta automático do sistema Climate x Business Analytics.</p>
                <p>Para configurar alertas, acesse o dashboard em http://localhost:8501</p>
            </div>
        </body>
        </html>
        """

class SlackNotifier:
    """Notificador para Slack"""
    
    def __init__(self, config):
        self.config = config
    
    async def send(self, alert: Alert):
        """Envia alerta para Slack"""
        severity_emojis = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢'
        }
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{severity_emojis.get(alert.severity.value, '⚪')} {alert.title}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Severidade:*\n{alert.severity.value.upper()}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Timestamp:*\n{alert.timestamp.strftime('%d/%m %H:%M')}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": alert.message
                }
            }
        ]
        
        if alert.impact_percentage:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Impacto Esperado:* {alert.impact_percentage:.1f}%"
                }
            })
        
        if alert.recommendations:
            rec_text = "*Recomendações:*\n"
            for rec in alert.recommendations:
                rec_text += f"• {rec}\n"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": rec_text
                }
            })
        
        payload = {
            "channel": self.config['channel'],
            "blocks": blocks
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.config['webhook_url'], json=payload) as response:
                if response.status != 200:
                    raise Exception(f"Slack webhook failed: {await response.text()}")
        
        return True

class TeamsNotifier:
    """Notificador para Microsoft Teams"""
    
    def __init__(self, config):
        self.config = config
    
    async def send(self, alert: Alert):
        """Envia alerta para Teams"""
        severity_colors = {
            'critical': 'FF0000',
            'high': 'FFA500',
            'medium': 'FFFF00',
            'low': '00FF00'
        }
        
        facts = [
            {"name": "Severidade", "value": alert.severity.value.upper()},
            {"name": "Data/Hora", "value": alert.timestamp.strftime('%d/%m/%Y %H:%M')}
        ]
        
        if alert.impact_percentage:
            facts.append({"name": "Impacto Esperado", "value": f"{alert.impact_percentage:.1f}%"})
        
        sections = [
            {
                "activityTitle": alert.title,
                "activitySubtitle": alert.message,
                "facts": facts,
                "markdown": True
            }
        ]
        
        if alert.recommendations:
            rec_text = "**Recomendações:**\n\n"
            for rec in alert.recommendations:
                rec_text += f"* {rec}\n"
            
            sections.append({
                "text": rec_text,
                "markdown": True
            })
        
        payload = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": severity_colors.get(alert.severity.value, '808080'),
            "summary": alert.title,
            "sections": sections
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.config['webhook_url'], json=payload) as response:
                if response.status != 200:
                    raise Exception(f"Teams webhook failed: {await response.text()}")
        
        return True

class WhatsAppNotifier:
    """Notificador para WhatsApp Business"""
    
    def __init__(self, config):
        self.config = config
    
    async def send(self, alert: Alert):
        """Envia alerta via WhatsApp"""
        message = f"""
*[{alert.severity.value.upper()}] {alert.title}*

{alert.message}

*Data/Hora:* {alert.timestamp.strftime('%d/%m/%Y %H:%M')}
"""
        
        if alert.impact_percentage:
            message += f"\n*Impacto Esperado:* {alert.impact_percentage:.1f}%"
        
        if alert.recommendations:
            message += "\n\n*Recomendações:*"
            for i, rec in enumerate(alert.recommendations, 1):
                message += f"\n{i}. {rec}"
        
        tasks = []
        for phone in self.config['phone_numbers']:
            payload = {
                "messaging_product": "whatsapp",
                "to": phone,
                "type": "text",
                "text": {"body": message}
            }
            
            headers = {
                "Authorization": f"Bearer {self.config['token']}",
                "Content-Type": "application/json"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.config['api_url'],
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status != 200:
                        raise Exception(f"WhatsApp API failed: {await response.text()}")
        
        return True

# =========================== UTILITÁRIOS DE DADOS ===========================

# utils/data_processor.py
"""
Utilitários para processamento e validação de dados
"""

class DataValidator:
    """Validador de dados climáticos e de negócio"""
    
    @staticmethod
    def validate_climate_data(df):
        """Valida dados climáticos"""
        errors = []
        warnings = []
        
        # Verificar colunas obrigatórias
        required_cols = ['data', 'temp_media', 'umid_mediana', 'precipitacao_total']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            errors.append(f"Colunas obrigatórias faltando: {missing_cols}")
        
        # Verificar tipos de dados
        if 'data' in df.columns:
            try:
                pd.to_datetime(df['data'])
            except:
                errors.append("Coluna 'data' não está em formato de data válido")
        
        # Verificar ranges de valores
        if 'temp_media' in df.columns:
            if df['temp_media'].min() < -50 or df['temp_media'].max() > 60:
                warnings.append("Temperaturas fora do range esperado (-50°C a 60°C)")
        
        if 'umid_mediana' in df.columns:
            if df['umid_mediana'].min() < 0 or df['umid_mediana'].max() > 100:
                errors.append("Umidade deve estar entre 0% e 100%")
        
        if 'precipitacao_total' in df.columns:
            if df['precipitacao_total'].min() < 0:
                errors.append("Precipitação não pode ser negativa")
        
        # Verificar dados faltantes
        missing_pct = df.isnull().sum() / len(df) * 100
        high_missing = missing_pct[missing_pct > 20]
        if not high_missing.empty:
            warnings.append(f"Colunas com >20% dados faltantes: {high_missing.to_dict()}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'missing_data': missing_pct.to_dict()
        }
    
    @staticmethod
    def impute_missing_data(df, method='interpolate'):
        """Imputa dados faltantes"""
        df_imputed = df.copy()
        
        numeric_cols = df_imputed.select_dtypes(include=[np.number]).columns
        
        if method == 'interpolate':
            df_imputed[numeric_cols] = df_imputed[numeric_cols].interpolate(method='linear')
        elif method == 'forward_fill':
            df_imputed[numeric_cols] = df_imputed[numeric_cols].fillna(method='ffill')
        elif method == 'mean':
            df_imputed[numeric_cols] = df_imputed[numeric_cols].fillna(df_imputed[numeric_cols].mean())
        
        return df_imputed

class DataAggregator:
    """Agregador de dados para diferentes granularidades"""
    
    @staticmethod
    def aggregate_to_daily(df):
        """Agrega dados para nível diário"""
        agg_rules = {
            'valor': 'sum',
            'temp_max': 'max',
            'temp_min': 'min',
            'temp_media': 'mean',
            'umid_max': 'max',
            'umid_min': 'min',
            'umid_mediana': 'median',
            'precipitacao_total': 'sum',
            'rad_max': 'max',
            'rad_min': 'min',
            'rad_mediana': 'median',
            'vento_raj_max': 'max',
            'vento_vel_media': 'mean'
        }
        
        # Filtrar apenas colunas que existem
        agg_rules = {k: v for k, v in agg_rules.items() if k in df.columns}
        
        df_daily = df.groupby(pd.Grouper(key='data', freq='D')).agg(agg_rules)
        return df_daily.reset_index()
    
    @staticmethod
    def aggregate_to_weekly(df):
        """Agrega dados para nível semanal"""
        df_weekly = df.groupby(pd.Grouper(key='data', freq='W')).agg({
            'valor': 'sum',
            'temp_media': 'mean',
            'precipitacao_total': 'sum',
            'umid_mediana': 'median'
        })
        return df_weekly.reset_index()
    
    @staticmethod
    def aggregate_to_monthly(df):
        """Agrega dados para nível mensal"""
        df_monthly = df.groupby(pd.Grouper(key='data', freq='M')).agg({
            'valor': 'sum',
            'temp_media': 'mean',
            'precipitacao_total': 'sum',
            'umid_mediana': 'median'
        })
        return df_monthly.reset_index()

# =========================== SCRIPT DE EXEMPLO ===========================

async def example_usage():
    """Exemplo de uso do sistema de notificações"""
    
    # Inicializar gerenciador
    manager = NotificationManager()
    
    # Criar alerta de teste
    alert = Alert(
        id="test_001",
        timestamp=datetime.now(),
        severity=AlertSeverity.HIGH,
        title="⚠️ Previsão de Chuva Forte",
        message="Chuva de 45mm prevista para amanhã pode reduzir vendas em 20%",
        data={
            "precipitacao_prevista": 45,
            "temperatura": 22,
            "umidade": 95
        },
        forecast_date=datetime.now() + timedelta(days=1),
        impact_percentage=-20,
        recommendations=[
            "Reforçar campanhas de delivery",
            "Aumentar estoque de produtos de inverno",
            "Preparar equipe para atendimento online"
        ]
    )
    
    # Enviar alerta
    await manager.send_alert(alert)
    
    # Ver sumário
    summary = manager.get_alert_summary(hours=24)
    print(json.dumps(summary, indent=2, default=str))

if __name__ == "__main__":
    # Executar exemplo
    asyncio.run(example_usage())