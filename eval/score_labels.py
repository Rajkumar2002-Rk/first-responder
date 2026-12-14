from labeller import suggest_labels, is_type_label, MODEL, MODEL_PRICES, suggest_labels_local, LOCAL_MODEL, suggest_labels_openai, OPENAI_MODEL
import json, os, time
from collections import Counter
from datetime import datetime
run_time = datetime.now().strftime("%Y-%m-%d %H:%M")
RUN_NOTE = "forced failure test (ollama off)"
SAMPLE_PER_REPO = 20
PROVIDER = "claude"
if PROVIDER == "local":
    label_fn = suggest_labels_local
    model_name = LOCAL_MODEL
elif PROVIDER == "claude":
    label_fn = suggest_labels
    model_name = MODEL
elif PROVIDER == "openai":
    label_fn = suggest_labels_openai
    model_name = OPENAI_MODEL
else:
    raise ValueError(f"{PROVIDER} unknown provider, check the spelling or change the provider")

def ratio(part, whole):
    if whole == 0:
        return None
    return part / whole

def pct(value):
    if value is None:
        return "n/a"
    return f"{value:.0%}"

def compare(predicted, golds):
    right = []
    wrong = []
    missed = []
    for label in predicted:
        if label in golds:
            right.append(label)
        else:
            if label not in golds:
                wrong.append(label)
    for gold in golds:
        if gold not in predicted:
            missed.append(gold)

    return {
        "right": right,
        "wrong":wrong,
        "missed":missed
    }

if __name__ == "__main__":
    with open("eval/data/dev.json") as f:
        dev = json.load(f)
    
    with open("eval/data/labels.json") as f:
        menus = json.load(f)

    sample =[]
    for repo in menus:
        repo_issues = [issue for issue in dev if issue["repo"] == repo]
        sample.extend(repo_issues[:SAMPLE_PER_REPO])

    total_right, total_wrong, total_missed = 0,0,0 
    total_input_tokens, total_output_tokens, total_time, slowest = 0,0,0,0
    all_wrong = [] 
    all_missed = []
    totals = Counter()
    failure = []
    
    for issue in sample:
       start_time = time.perf_counter()
       try:
           result = label_fn(issue,menus[issue["repo"]])
       except Exception as error:
           print(f"Repo {issue["repo"]} failed on number {issue["number"]} with {type(error).__name__}: {error}")
           failure.append({"repo": issue["repo"], "number": issue["number"], "error": f"{type(error).__name__}: {error}"})
           result = {"labels": [], "input_tokens": 0, "output_tokens": 0}
       end_time = time.perf_counter()
       seconds = end_time - start_time
       bot_type = [label for label in result["labels"] if is_type_label(issue["repo"], label)]
       bot_other = [label for label in result["labels"] if not is_type_label(issue["repo"], label)]
       gold_type = [label for label in issue["labels"] if is_type_label(issue["repo"], label)]
       gold_other = [label for label in issue["labels"] if not is_type_label(issue["repo"], label)]
       type_scores = compare(bot_type, gold_type)
       other_scores = compare(bot_other, gold_other)
       comprasion = compare(result["labels"], issue["labels"])
       for pile, scores in [("type", type_scores), ("other", other_scores)]:
        for kind in ["right", "wrong", "missed"]:
            totals[f"{pile}_{kind}"] += len(scores[kind])
       all_wrong.extend(comprasion["wrong"])
       all_missed.extend(comprasion["missed"])
       total_right = total_right + len(comprasion["right"])
       total_wrong = total_wrong + len(comprasion["wrong"])
       total_missed = total_missed + len(comprasion["missed"])
       total_input_tokens = total_input_tokens + result["input_tokens"]
       total_output_tokens = total_output_tokens + result["output_tokens"]
       if slowest <= seconds:
           slowest = seconds
       total_time = total_time + seconds
       print(f"Repo Name: {issue["repo"]} | Issue Number: {issue["number"]} | bot labels: {result["labels"]} | maintainer labels: {issue["labels"]} | right: {len(comprasion["right"])} | wrong: {len(comprasion["wrong"])} | missed: {len(comprasion["missed"])} | time: {seconds:.2f}")

    precision = ratio(total_right, total_right + total_wrong)
    recall = ratio(total_right , total_right + total_missed)
    type_precision = ratio(totals["type_right"], totals["type_right"] + totals["type_wrong"])
    type_recall = ratio(totals["type_right"], totals["type_right"] + totals["type_missed"])
    other_precision = ratio(totals["other_right"], totals["other_right"] + totals["other_wrong"])
    other_recall = ratio(totals["other_right"], totals["other_right"] + totals["other_missed"])

    print(f"TYPE  | right {totals['type_right']} | wrong {totals['type_wrong']} | missed {totals['type_missed']} | P {pct(type_precision)} | R {pct(type_recall)}")

    print(f"OTHER | right {totals['other_right']} | wrong {totals['other_wrong']} | missed {totals['other_missed']} | P {pct(other_precision)} | R {pct(other_recall)}")

    total_cost = (total_input_tokens * (MODEL_PRICES[model_name]["input_tokens"]) / 1_000_000) + (total_output_tokens * (MODEL_PRICES[model_name]["output_tokens"]) / 1_000_000)
    print(f"Total Right: {total_right} | Total_wrong: {total_wrong} | Total_missed: {total_missed} | Total_failed: {len(failure)} | precision: {pct(precision)} | recall: {pct(recall)} | Total cost: {total_cost:.4f} | Avg_time: {ratio(total_time, len(sample)):.2f} | slowest: {slowest:.2f}")

    print(f"10 Most common wrong labels: {Counter(all_wrong).most_common(10)}\n10 Most common missed labels: {Counter(all_missed).most_common(10)}")

    for fail in failure:
        print(f"Repo: {fail["repo"]} | Number: {fail["number"]} | Error: {fail["error"]}")

    line = f"{run_time} | {RUN_NOTE} | {model_name} | n: {len(sample)} | right: {total_right} | wrong: {total_wrong} |  missed: {total_missed} | failed: {len(failure)} | precision: {pct(precision)} | recall: {pct(recall)} | Cost: ${total_cost:.4f} | type P {pct(type_precision)} R {pct(type_recall)} | other P {pct(other_precision)} R {pct(other_recall)} | Avg_time: {ratio(total_time, len(sample)):.2f} | slowest: {slowest:.2f} "

    os.makedirs("eval/results", exist_ok=True)
    with open("eval/results/runs.txt", "a") as f:
        f.write(line + "\n")

