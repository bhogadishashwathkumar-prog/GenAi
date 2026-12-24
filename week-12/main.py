
import csv
import time
import requests
from statistics import mean

# Ollama local configuration
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:3b"

# Same prompts for every configuration
PROMPTS = [
    "Explain artificial intelligence in simple words.",
    "What are the advantages of renewable energy?",
    "Explain how machine learning works with an example."
]

# Generation configurations
CONFIGURATIONS = [
    {
        "name": "Conservative",
        "temperature": 0.2,
        "top_p": 0.8,
        "max_tokens": 256
    },
    {
        "name": "Balanced",
        "temperature": 0.5,
        "top_p": 0.9,
        "max_tokens": 256
    },
    {
        "name": "Creative",
        "temperature": 0.8,
        "top_p": 0.95,
        "max_tokens": 256
    }
]


def generate(prompt, config):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": config["temperature"],
            "top_p": config["top_p"],
            "num_predict": config["max_tokens"]
        }
    }

    start = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    latency = time.perf_counter() - start
    response.raise_for_status()

    data = response.json()

    answer = data["response"]
    output_tokens = data.get("eval_count", 0)

    return answer, latency, output_tokens


def main():
    results = []

    print("\nGENERATION DEFAULTS EXPERIMENT")
    print("=" * 55)
    print("Model:", MODEL)
    print("Provider: Ollama (Local)")
    print("Total configurations:", len(CONFIGURATIONS))

    # Check Ollama connection
    try:
        requests.get(
            "http://localhost:11434/api/tags",
            timeout=5
        ).raise_for_status()
    except requests.RequestException:
        print("\nOllama is not running!")
        print("Start Ollama and try again.")
        return

    # Run experiments
    for config in CONFIGURATIONS:
        print("\n" + "=" * 55)
        print("Testing:", config["name"])
        print("Temperature:", config["temperature"])
        print("Top-P:", config["top_p"])
        print("Max tokens:", config["max_tokens"])

        for index, prompt in enumerate(PROMPTS, 1):
            print(f"\nPrompt {index}: {prompt}")

            try:
                answer, latency, tokens = generate(prompt, config)

                print("\nGenerated Response:")
                print(answer)

                print(f"\nLatency: {latency:.2f} seconds")
                print("Output tokens:", tokens)

                while True:
                    try:
                        score = int(
                            input("Rate quality (1-5): ")
                        )
                        if 1 <= score <= 5:
                            break
                    except ValueError:
                        pass

                    print("Enter a number from 1 to 5.")

                results.append({
                    "configuration": config["name"],
                    "temperature": config["temperature"],
                    "top_p": config["top_p"],
                    "max_tokens": config["max_tokens"],
                    "latency": round(latency, 3),
                    "output_tokens": tokens,
                    "quality_score": score
                })

            except requests.RequestException as error:
                print("Generation failed:", error)
                print("Experiment stopped.")
                return

    # Save actual measurements
    if not results:
        print("No experiment results available.")
        return

    with open(
        "experiment_results.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    # Analyze results
    print("\n\nEXPERIMENT SUMMARY")
    print("=" * 65)

    summaries = []

    for config in CONFIGURATIONS:
        rows = [
            row for row in results
            if row["configuration"] == config["name"]
        ]

        summary = {
            **config,
            "avg_quality": mean(
                row["quality_score"] for row in rows
            ),
            "avg_latency": mean(
                row["latency"] for row in rows
            ),
            "avg_tokens": mean(
                row["output_tokens"] for row in rows
            )
        }

        summaries.append(summary)

        print(f"\n{config['name']}")
        print(f"Average quality: {summary['avg_quality']:.2f}/5")
        print(f"Average latency: {summary['avg_latency']:.2f}s")
        print(f"Average tokens: {summary['avg_tokens']:.1f}")

    # Select best configuration
    best = max(
        summaries,
        key=lambda item: (
            item["avg_quality"],
            -item["avg_latency"],
            -item["avg_tokens"]
        )
    )

    print("\n" + "=" * 65)
    print("SELECTED GENERATION DEFAULTS")
    print("=" * 65)

    print("Model:", MODEL)
    print("Temperature:", best["temperature"])
    print("Top-P:", best["top_p"])
    print("Maximum output tokens:", best["max_tokens"])

    print("\nSelection based on:")
    print("- Average human quality rating")
    print("- Lower latency as a tie-breaker")
    print("- Lower token usage as a further tie-breaker")

    print("\nResults saved in experiment_results.csv")
    print("Use these measurements to complete ADR-001.")


if __name__ == "__main__":
    main()
