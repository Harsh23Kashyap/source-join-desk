"""Deterministic retrieval policies using queries, card text and public card identities."""
from collections import Counter, defaultdict
import math
import re
import numpy as np

TOKEN = re.compile(r'[a-z0-9]+')
LINK = re.compile(r'https?://huggingface\.co/(datasets/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)')
POLICIES = ('bm25', 'entity_first', 'lexical_diversity', 'linked_coverage')


def tokens(text):
    return TOKEN.findall(text.lower())


class Index:
    def __init__(self, cards):
        self.cards = cards
        self.ids = [row['id'] for row in cards]
        self.positions = {key: i for i, key in enumerate(self.ids)}
        self.terms = [Counter(tokens(row['id'] + '\n' + row['text'])) for row in cards]
        lengths = np.array([sum(row.values()) for row in self.terms], dtype=float)
        average = float(np.mean(lengths))
        postings = defaultdict(list)
        for i, row in enumerate(self.terms):
            for term, frequency in row.items():
                postings[term].append((i, frequency))
        self.postings = {}
        for term, values in postings.items():
            indices = np.array([i for i, _ in values], dtype=int)
            frequency = np.array([v for _, v in values], dtype=float)
            idf = math.log(1 + (len(cards) - len(values) + 0.5) / (len(values) + 0.5))
            weights = idf * frequency * 2.2 / (frequency + 1.2 * (0.25 + 0.75 * lengths[indices] / average))
            self.postings[term] = indices, weights
        self.identifiers = [re.compile(r'(?<![a-z0-9_.-])' + re.escape(key.split(':', 1)[1].lower()) + r'(?![a-z0-9_.-])') for key in self.ids]
        self.links = []
        for row in cards:
            neighbors = set()
            for match in LINK.finditer(row['text']):
                kind = 'dataset' if match.group(1) else 'model'
                key = kind + ':' + match.group(2).rstrip('.')
                if key in self.positions and key != row['id']:
                    neighbors.add(self.positions[key])
            self.links.append(sorted(neighbors))

    def scores(self, query):
        score = np.zeros(len(self.cards))
        for term in sorted(set(tokens(query))):
            if term in self.postings:
                positions, weights = self.postings[term]
                score[positions] += weights
        return score

    def rank(self, query, policy, budget):
        if policy not in POLICIES or not 1 <= budget <= len(self.cards):
            raise ValueError('Unknown policy or invalid budget')
        score = self.scores(query)
        order = sorted(range(len(self.cards)), key=lambda i: (-round(float(score[i]), 10), self.ids[i]))
        if policy == 'bm25':
            return [{'id': self.ids[i], 'reason': 'bm25', 'score': float(score[i])} for i in order[:budget]]
        lower = query.lower()
        explicit = [i for i in order if self.identifiers[i].search(lower)]
        chosen = explicit[:budget]
        reasons = {i: 'explicit_identity' for i in chosen}
        if policy == 'entity_first':
            chosen += [i for i in order if i not in chosen][:budget - len(chosen)]
        else:
            for i in order:
                if len(chosen) >= min(2, budget):
                    break
                if i not in chosen:
                    chosen.append(i)
                    reasons[i] = 'initial_bm25'
            query_terms = set(tokens(query))
            denominator = max(1, len(query_terms))
            scale = max(1e-12, float(score[order[0]]))
            query_sets = [set(row) & query_terms for row in self.terms]
            while len(chosen) < budget:
                linked = set().union(*(set(self.links[i]) for i in chosen))
                pool = set(order[:100]) | (linked if policy == 'linked_coverage' else set())
                pool.difference_update(chosen)
                if not pool:
                    pool = set(order) - set(chosen)
                covered = set().union(*(query_sets[i] for i in chosen))
                def utility(i):
                    novel = len(query_sets[i] - covered) / denominator
                    redundancy = max((len(query_sets[i] & query_sets[j]) /
                                      max(1, len(query_sets[i] | query_sets[j])) for j in chosen), default=0)
                    link_bonus = 0.15 if policy == 'linked_coverage' and i in linked else 0
                    return float(score[i]) / scale + 0.25 * novel - 0.15 * redundancy + link_bonus
                best = min(pool, key=lambda i: (-round(utility(i), 12), self.ids[i]))
                chosen.append(best)
                reasons[best] = 'card_link_and_coverage' if policy == 'linked_coverage' and best in linked else 'lexical_coverage'
        return [{'id': self.ids[i], 'reason': reasons.get(i, 'bm25'), 'score': float(score[i])} for i in chosen]
