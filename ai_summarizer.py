"""
AI-powered summarizer using Claude API.
"""
from typing import List, Dict, Any
from anthropic import Anthropic
import config


class AISummarizer:
    """Generates summaries of chat conversations using Claude AI."""

    def __init__(self):
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

    def format_messages_for_analysis(self, messages: List[Dict[str, Any]]) -> str:
        """Format messages into a readable text for AI analysis."""
        formatted_lines = []

        for msg in messages:
            # Format user display name
            username = msg.get('username', '')
            first_name = msg.get('first_name', '')
            last_name = msg.get('last_name', '')

            if username:
                display_name = f"@{username}"
            elif first_name or last_name:
                display_name = f"{first_name or ''} {last_name or ''}".strip()
            else:
                display_name = f"User{msg['user_id']}"

            timestamp = msg['timestamp']
            text = msg['text']

            formatted_lines.append(f"[{timestamp}] {display_name}: {text}")

        return "\n".join(formatted_lines)

    async def generate_summary(
        self,
        messages: List[Dict[str, Any]],
        chat_id: int
    ) -> Dict[str, Any]:
        """
        Generate a summary of the daily chat messages.

        Args:
            messages: List of message dictionaries
            chat_id: The chat ID (used for generating message links)

        Returns:
            Dictionary containing the summary structure with topics
        """
        if not messages:
            return {
                "has_content": False,
                "topics": [],
                "participants": []
            }

        formatted_text = self.format_messages_for_analysis(messages)

        prompt = f"""Проанализируй эту переписку из Telegram-чата и создай структурированное саммари.

Переписка:
{formatted_text}

Задача:
1. Определи основные темы, которые обсуждались в чате
2. Для каждой темы укажи:
   - Краткое название темы
   - Краткое описание (2-3 предложения)
   - Индекс первого сообщения в этой теме (порядковый номер в списке, начиная с 0)
   - Список участников, которые обсуждали эту тему (используй их имена как они указаны в сообщениях)

Верни ответ СТРОГО в следующем JSON формате (без дополнительного текста):
{{
  "topics": [
    {{
      "title": "Название темы",
      "description": "Описание того, что обсуждалось",
      "first_message_index": 0,
      "participants": ["Имя1", "Имя2"]
    }}
  ]
}}

ВАЖНО:
- Группируй близкие по смыслу сообщения в одну тему
- Если была просто обычная беседа без конкретной темы, назови это "Общение"
- Индекс сообщения должен быть числом от 0 до {len(messages)-1}
- Используй имена участников точно как они указаны в сообщениях"""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            result_text = response.content[0].text

            # Parse JSON response
            import json

            # Extract JSON from response (in case there's extra text)
            json_start = result_text.find('{')
            json_end = result_text.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                result_text = result_text[json_start:json_end]

            summary_data = json.loads(result_text)

            # Collect all unique participants
            all_participants = set()
            for topic in summary_data.get('topics', []):
                # Add message_id for creating links
                if 'first_message_index' in topic:
                    idx = topic['first_message_index']
                    if 0 <= idx < len(messages):
                        topic['message_id'] = messages[idx]['message_id']

                # Collect participants
                for participant in topic.get('participants', []):
                    all_participants.add(participant)

            summary_data['participants'] = sorted(list(all_participants))
            summary_data['has_content'] = len(summary_data.get('topics', [])) > 0

            return summary_data

        except Exception as e:
            print(f"Error generating summary: {e}")
            # Return a basic summary on error
            participants = set()
            for msg in messages:
                username = msg.get('username', '')
                first_name = msg.get('first_name', '')
                last_name = msg.get('last_name', '')

                if username:
                    display_name = f"@{username}"
                elif first_name or last_name:
                    display_name = f"{first_name or ''} {last_name or ''}".strip()
                else:
                    display_name = f"User{msg['user_id']}"

                participants.add(display_name)

            return {
                "has_content": True,
                "topics": [{
                    "title": "Общение",
                    "description": "В чате была активность, но не удалось сгенерировать детальное саммари.",
                    "message_id": messages[0]['message_id'],
                    "participants": sorted(list(participants))
                }],
                "participants": sorted(list(participants))
            }

    def format_summary_message(
        self,
        summary: Dict[str, Any],
        chat_id: int,
        date_str: str
    ) -> str:
        """
        Format the summary into a readable Telegram message.

        Args:
            summary: The summary data from generate_summary
            chat_id: The chat ID (used for message links)
            date_str: Date string for the summary

        Returns:
            Formatted message text
        """
        if not summary.get('has_content'):
            return f"📊 Саммари за {date_str}\n\nВ этот день в чате не было активности."

        message_parts = [
            f"📊 Саммари за {date_str}",
            "",
            f"👥 Участники: {', '.join(summary['participants'])}",
            "",
            "📝 Обсуждаемые темы:",
            ""
        ]

        for i, topic in enumerate(summary['topics'], 1):
            message_parts.append(f"{i}. {topic['title']}")
            message_parts.append(f"   {topic['description']}")

            # Add link to first message
            if 'message_id' in topic:
                # Telegram message link format for group chats
                # Note: chat_id for groups is negative, need to convert
                chat_id_str = str(abs(chat_id))
                if chat_id < 0:
                    # Remove the leading '100' if it's a supergroup
                    if chat_id_str.startswith('100'):
                        chat_id_str = chat_id_str[3:]

                message_link = f"https://t.me/c/{chat_id_str}/{topic['message_id']}"
                message_parts.append(f"   🔗 Перейти к началу: {message_link}")

            message_parts.append(f"   👤 Участники: {', '.join(topic['participants'])}")
            message_parts.append("")

        return "\n".join(message_parts)
