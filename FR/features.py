import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer

import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
nltk.download('stopwords')

word_tokenizer = word_tokenize

from collections import Counter

from typing import List, Dict

def _pseudoprefix(text:str, prefix_len:int=3) -> List[str]:
    """Fonction qui renvoie les pseudo-préfixes de taille 
    prefix_len pour tous les mots de longueur > prefix_len.

    Args:
        text (str): texte dont on veut la liste des pseudo-préfixes
        prefix_len (int, optional): Longueur des préfixes extraits. Defaults to 3.

    Returns:
        List[str]: Liste des pseudo-préfixes du texte.
    """
    words = text.lower().split(sep=" ")
    prefixes = [w[:prefix_len] for w in words if len(w) > prefix_len]
    return prefixes

def _pseudosuffix(text:str, suffix_len:int=3) -> List[str]:
    """Fonction qui renvoie les pseudo-suffixes de taille 
    prefix_len pour tous les mots de longueur > prefix_len.

    Args:
        text (str): texte dont on veut la liste des pseudo-suffixes
        prefix_len (int, optional): Longueur des préfixes extraits. Defaults to 3.

    Returns:
        List[str]: Liste des pseudo-suffixes du texte.
    """
    words = text.lower().split(sep=" ")
    suffixes = [w[:suffix_len] for w in words if len(w) > suffix_len]
    return suffixes

def bag_of_pseudoaffix(text:str, affix_type:str, affix_len:int=3) -> Dict[str, int]:
    if affix_type == "prefix":
        affix_func = _pseudoprefix
    elif affix_type == "suffix":
        affix_func = _pseudosuffix
    else:
        raise TypeError("Incorrect affix_type. Value must be either 'prefix' or 'suffix'.")

    vectorizer = CountVectorizer(analyzer=affix_func)
    vectorizer.fit(text)
    #print(vectorizer.vocabulary_)
    return vectorizer.vocabulary_

def bag_of_words(text:str) -> Dict[str, int]:
    vectorizer = CountVectorizer(analyzer="word")
    vectorizer.fit(text)
    return vectorizer.vocabulary_

def bag_of_stopwords(text:str, language="french") -> Dict[str, int]:
    stop_words = set(stopwords.words(language))
    words = text.split(sep=" ")
    text_stopwords = [w for w in words if w in stop_words]

    vectorizer = CountVectorizer(analyzer="word")
    vectorizer.fit(text_stopwords)
    return vectorizer.vocabulary_

def lexical_density(text:str, language="french") -> float:
    stop_words = set(stopwords.words(language))
    words = text.split(sep=" ")
    full_words = [w for w in words if w not in stop_words]
    return len(full_words)/len(words)
