import asyncio

from src.process import client_setup, get_resource_content, model_setup


EXPERIMENTS = (
    (
        "entry-weather-example://weather-letter",
        "Синоптики говорят, что в вашем далеком краю сегодня ...",
        "Как шаблон предлагает начать сообщение о погоде? Процитируй эту фразу дословно.",
    ),
    (
        "info-excursion://Paris-trips",
        "Экскурсия 1: Лувр",
        "Куда ведёт маршрут после осмотра Лувра?",
    ),
)


async def main():
    client = client_setup(include_web_search=False)
    model = model_setup()
    print(f"Модель OpenRouter: {model.model_name}", flush=True)

    for uri, original, question in EXPERIMENTS:
        current = await get_resource_content(client, uri)
        print(f"\nРесурс: {uri}\nВопрос: {question}")
        versions = (
            ("Исходный текст (сохранённая копия)", original),
            ("Текущий текст (MCP)", current),
        )
        for label, content in versions:
            print(f"\n{label}\n{content}", flush=True)
            instructions = (
                "Ответь кратко по-русски, опираясь на ресурс ниже. "
                "Если в ресурсе нет ответа, прямо скажи об этом.\n\n"
                f"{content}"
            )
            answer = await model.ainvoke(
                [("system", instructions), ("user", question)],
                extra_body={"reasoning": {"enabled": False}},
            )
            if not answer.content or answer.response_metadata.get("finish_reason") == "length":
                raise RuntimeError(f"Модель вернула пустой или неполный ответ для ресурса {uri}.")
            print(f"Ответ модели:\n{answer.content}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
