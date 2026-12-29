import os
import csv
from pymining import seqmining
import time
import sys


write_results_to_file = True

min_support = 0.03
risup = 1.0
experiment = 0
percentage_of_elements = 100


if len(sys.argv) == 5:
    min_support = float(sys.argv[1])
    risup = float(sys.argv[2])
    experiment = int(sys.argv[3])
    percentage_of_elements = int(sys.argv[4])


data_dir = "GT_and_CSV_files"
num_of_file = '_(' + str(experiment) + ')'
file_name_csv = data_dir + "/crs" + str(percentage_of_elements) + num_of_file + ".csv"
file_name_gt  = data_dir + "/ground_truth_sequences.csv"
found_chains_file = "found_chains.txt"


def is_subsequence(seq1, seq2):

    iter_seq = iter(seq2)
    return all(item in iter_seq for item in seq1)


def is_subset(seq1, seq2):

    return set(seq1).issubset(set(seq2))


def remove_duplicates(list_of_lists):

    seen = set()
    no_duplicates = []
    for lst in list_of_lists:
        tuple_version = tuple(lst)

        if tuple_version not in seen:
            seen.add(tuple_version)
            no_duplicates.append(lst)
    return no_duplicates


def remove_subsequences(list_os_lists):


    list_os_lists.sort(key=len)
    to_remove = set()
    for i in range(len(list_os_lists)):
        for j in range(i+1, len(list_os_lists)):
            if is_subsequence(list_os_lists[i], list_os_lists[j]):
                to_remove.add(tuple(list_os_lists[i]))
                break
    return [list(item) for item in list_os_lists if tuple(item) not in to_remove]


def findCorrespondingGTseq(chain, gt_sequences):

    max_common_count = 0
    most_common_sublist = []
    for sublist in gt_sequences:
        common_count = len(set(chain) & set(sublist))
        if common_count > max_common_count:
            max_common_count = common_count
            most_common_sublist = sublist
    return most_common_sublist


def calculatePrecision(predicted, ground_truth):

    gt_set = set(ground_truth)
    predicted_set = set(predicted)
    TP = predicted_set.intersection(gt_set)
    precision = len(TP) / len(predicted_set) if predicted_set else 0
    return precision


def calculateRecall(predicted, ground_truth):

    gt_set = set(ground_truth)
    predicted_set = set(predicted)
    TP = predicted_set.intersection(gt_set)
    recall = len(TP) / len(gt_set) if gt_set else 0
    return recall


def calculateAccuracy(predicted, ground_truth):

    gt_set = set(ground_truth)
    predicted_set = set(predicted)
    TP = predicted_set.intersection(gt_set)
    total_elements = len(predicted_set.union(gt_set))
    accuracy = len(TP) / total_elements if total_elements else 0
    return accuracy


def precedingCredentials(chains):

    preceding = {}
    for chain in chains:
        for position, credential in enumerate(chain):
            preceding.setdefault(credential, set()).update(chain[:position])
    return preceding


def inferCredentials(row, preceding):

    held = set(row)
    inferred = set()
    for credential in held:
        inferred |= preceding.get(credential, set())
    return inferred - held


if __name__ == "__main__":

    num_of_rows = 0
    dataset = []
    try:
        with open(file_name_csv, 'r') as file:
            reader = csv.reader(file)
            for row in reader:
                if row:
                    num_of_rows += 1
                    dataset.append(row)
    except FileNotFoundError:
        print("The file ", file_name_csv, " does not exist!")
        sys.exit()


    ground_truth_sequences = []
    try:
        with open(file_name_gt, 'r') as file:
            reader = csv.reader(file)
            for row in reader:
                if row:
                    ground_truth_sequences.append(row)
    except FileNotFoundError:
        print("The file ", file_name_gt, " does not exist!")


    start_time = time.time()

    gsp_results = seqmining.freq_seq_enum(dataset, min_support * num_of_rows)
    frequent_sequences = []
    for sec in gsp_results:
        if len(sec[0]) >= 2:

            frequent_sequences.append((list(sec[0]), sec[1]))


    chains = []

    for fs, subsequences_count in frequent_sequences:
        subsets_count = 0
        for row in dataset:
            if is_subset(fs, row):
                subsets_count += 1
        if subsequences_count / subsets_count >= risup:
            if fs not in chains:
                chains.append(fs)


    chains = remove_duplicates(chains)
    chains = remove_subsequences(chains)

    chain_duration = time.time() - start_time

    preceding = precedingCredentials(chains)
    inferred_of = [inferCredentials(row, preceding) for row in dataset]

    duration = time.time() - start_time

    print("\n\nChains:\n")
    for chain in chains:
        print(chain)


    TP = 0
    FP = 0
    FN = 0
    later = 0
    sum_corr_lengths = 0
    sum_inter_lengths = 0

    for row, inferred in zip(dataset, inferred_of):
        held = set(row)
        corresponding = findCorrespondingGTseq(held, ground_truth_sequences)
        positions = [i for i, credential in enumerate(corresponding) if credential in held]
        last = max(positions) if positions else 0
        preceding_part = set(corresponding[:last])
        following_part = set(corresponding[last + 1:])

        sum_corr_lengths += len(preceding_part)
        sum_inter_lengths += len((held | inferred) & preceding_part)

        TP += len(inferred & preceding_part)
        FP += len(inferred - set(corresponding))
        FN += len(preceding_part - held - inferred)
        later += len(inferred & following_part)


    found = [findCorrespondingGTseq(chain, ground_truth_sequences) for chain in chains]
    not_found = [sequence for sequence in ground_truth_sequences if sequence not in found]


    coverage = sum_inter_lengths / sum_corr_lengths if sum_corr_lengths > 0 else 0
    overall_accuracy = TP / (TP + FP + FN) if (TP + FP + FN) > 0 else 0
    overall_precision = TP / (TP + FP) if (TP + FP) > 0 else 0
    overall_recall = TP / (TP + FN) if (TP + FN) > 0 else 0
    f1 = 2 * (overall_precision * overall_recall) / (overall_precision + overall_recall) if (overall_precision + overall_recall) > 0 else 0
    if TP + FP + FN == 0:
        overall_accuracy = overall_precision = overall_recall = f1 = 1.0


    if chains:
        sum_accuracy = 0
        sum_precision = 0
        sum_recall = 0
        sum_chain_corr_lengths = 0
        sum_chain_inter_lengths = 0

        for count, (chain, corresponding) in enumerate(zip(chains, found), start=1):
            sum_chain_inter_lengths += len(set(chain) & set(corresponding))
            sum_chain_corr_lengths += len(corresponding)
            sum_accuracy += calculateAccuracy(chain, corresponding)
            sum_precision += calculatePrecision(chain, corresponding)
            sum_recall += calculateRecall(chain, corresponding)

        chain_coverage = sum_chain_inter_lengths / sum_chain_corr_lengths if sum_chain_corr_lengths else 0
        chain_accuracy = sum_accuracy / count
        chain_precision = sum_precision / count
        chain_recall = sum_recall / count
        chain_f1 = 2 * (chain_precision * chain_recall) / (chain_precision + chain_recall) if (chain_precision + chain_recall) > 0 else 0
    else:
        chain_accuracy = chain_precision = chain_recall = chain_f1 = chain_coverage = 0


    print("\n\n_________________________________________________________\n\nMetrics: ")
    print(f" Running time: {duration:.3f}")
    print(f" Overall Coverage: {coverage:.4f}")
    print(f" Overall Accuracy: {overall_accuracy:.4f}")
    print(f" Overall Precision: {overall_precision:.4f}")
    print(f" Overall Recall: {overall_recall:.4f}")
    print(f" Overall F1 score: {f1:.4f}")


    formatted_risup = "{:.1f}".format(risup)


    if write_results_to_file:
        results_file_name = 'gspx_results/min_support_' + str(min_support) + '/gspx_risup_' + formatted_risup + '.txt'
        wallet_results_file_name = 'gspx_results/min_support_' + str(min_support) + '/gspx_risup_' + formatted_risup + '_wallet.txt'
        os.makedirs(os.path.dirname(results_file_name), exist_ok=True)
        with open(results_file_name, 'a') as file:
            file.write(f"\n{percentage_of_elements}  {chain_duration:.3f}  {chain_coverage:.4f} {chain_accuracy:.4f} {chain_precision:.4f}  {chain_recall:.4f}  {chain_f1:.4f}  ")
            if percentage_of_elements == 100:
                file.write("\n")
        with open(wallet_results_file_name, 'a') as file:
            file.write(f"\n{percentage_of_elements}  {duration:.3f}  {coverage:.4f} {overall_accuracy:.4f} {overall_precision:.4f}  {overall_recall:.4f}  {f1:.4f}  ")
            if percentage_of_elements == 100:
                file.write("\n")
        with open(found_chains_file, 'w') as file:
            file.write(f"min_support {min_support}, risup {risup}, experiment {experiment}, percentage {percentage_of_elements}\n")
            file.write(f"\nfound chains: {len(chains)}\n")
            for chain in chains:
                file.write(" -> ".join(chain) + "\n")
            file.write(f"\nground-truth chains matched by no found chain: {len(not_found)}\n")
            for sequence in not_found:
                file.write(" -> ".join(sequence) + "\n")
            file.write(f"\npredicted credentials after the last visible one (not scored): {later}\n")


    print("\n\nexiting...")
