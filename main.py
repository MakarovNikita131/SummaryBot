import requests
from langchain_text_splitters import RecursiveCharacterTextSplitter
from concurrent.futures import ThreadPoolExecutor, as_completed

API_AI = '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'
link = "https://openrouter.ai/api/v1"
model = 'deepseek/deepseek-chat-v3.1:free'
short_text_input = 8000
max_output_token = 500
timeout = 120


def chat(prompt):
    headers = {
        "Authorization": f"Bearer {API_AI}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_output_token,
    }

    r = requests.post(f"{link}/chat/completions", headers=headers, json=payload, timeout=timeout)
    if r.status_code != 200:
        raise RuntimeError(f"OpenRouter {r.status_code}: {r.text}")

    return r.json()["choices"][0]["message"]["content"].strip()


def summarize_short(text):
    prompt = (
            "Сделай summary текста строго в формате ниже.\n"
            "ТРЕБУЕМЫЙ ФОРМАТ:\n"
            "Summary:\n"
            "1. пункт\n"
            "(столько пунктов, сколько нужно по смыслу)\n\n"
            "Вывод:\n"
            "(1–2 предложения)\n\n"
            "Правила:\n"
            "- Используй ровно нумерацию вида '1. ', '2. ', без дополнительных символов и подзаголовков.\n"
            "- Не добавляй вводных слов, не пиши ничего кроме саммари и блока 'вывод:'.\n"
            "- Если пользователь отправил что-то неразумное, в том числе какие-то неразумные комбинации букв или слов"
            ", то не отправляй ему summary,"
            "а просто попроси нормальный текст(Самое важное правило!)'.\n"
            "- Пункты должны быть краткими и фактологичными.\n\n"
            "Обрати внимание на смысл в выводе и в самих пунктах, все должно быть осмысленным!\n" + text
    )
    return chat(prompt)


def split_into_chunks(text: str, chunk_size: int = 4000, chunk_overlap: int = 200):
    text = "\n".join(line.strip() for line in text.splitlines())
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_text(text)


def summarize_chunk(chunk):
    prompt = "Напиши краткое содержание именно этого текста:\n\n" + chunk
    return chat(prompt)


def reduce_summaries(items):
    joined = "\n".join(x for x in items if x and x.strip())
    prompt = (
            "Сделай summary текста строго в формате ниже.\n"
            "ТРЕБУЕМЫЙ ФОРМАТ:\n"
            "Summary:\n"
            "1. пункт\n"
            "(столько пунктов, сколько нужно по смыслу)\n\n"
            "Вывод:\n"
            "(1–2 предложения)\n\n"
            "Правила:\n"
            "- Используй ровно нумерацию вида '1. ', '2. ', без дополнительных символов и подзаголовков.\n"
            "- Не добавляй вводных слов, не пиши ничего кроме саммари и блока 'вывод:'.\n"
            "- Если пользователь отправил что-то неразумное, в том числе какие-то неразумные комбинации букв или слов"
            ", то не отправляй ему summary,"
            "а просто попроси нормальный текст(Самое важное правило!)'.\n"
            "- Пункты должны быть краткими и фактологичными.\n\n"
            "Обрати внимание на смысл в выводе и в самих пунктах, все должно быть осмысленным!\n" + joined
    )
    return chat(prompt)


def map_parallel(chunks: list[str], max_workers: int = 2):
    results = [None] * len(chunks)
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        fut2i = {ex.submit(summarize_chunk, ch): i for i, ch in enumerate(chunks)}
        for fut in as_completed(fut2i):
            results[fut2i[fut]] = fut.result()
    return results


def summarize_map_reduce(text):
    chunks = split_into_chunks(text)
    if len(chunks) == 1:
        return summarize_short(chunks[0])
    partials = map_parallel(chunks, max_workers=4)
    return reduce_summaries(partials)


def auto_summarize(text):
    text = text.strip()
    if len(text) <= short_text_input:
        return summarize_short(text)
    return summarize_map_reduce(text)
