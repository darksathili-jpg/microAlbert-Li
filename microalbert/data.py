"""Fenêtres complètes sur documents déjà partitionnés et encadrés par BOS/EOS."""


def windows(documents, context, stride=1):
    if type(context) is not int or type(stride) is not int or min(context, stride) < 1:
        raise ValueError("Contexte et pas entiers positifs attendus")
    for document in documents:
        for start in range(0, len(document) - context, stride):
            yield list(document[start:start + context]), list(document[start + 1:start + context + 1])


def dialogue_batch(examples, context, *, eos, pad, response_only):
    """Aligne le masque sur Y et garde au plus les dernières cibles valides.

    Chaque exemple associe un prompt non vide et une réponse sans EOS.
    Un EOS est ajouté à la cible de fin, puis le contexte est tronqué à gauche.
    """
    if type(context) is not int or context < 1 or eos == pad or not examples:
        raise ValueError("Configuration ou corpus invalide")
    x, y, mask = [], [], []
    for prompt, response in examples:
        if not prompt or any(token in (pad, eos) for token in (*prompt, *response)):
            raise ValueError("Prompt vide ou symbole réservé dans le dialogue")
        stream = [*prompt, *response, eos]
        selected = [(a, b, not response_only or i >= len(prompt))
                    for i, (a, b) in enumerate(zip(stream, stream[1:]), 1)][-context:]
        selected += [(pad, pad, False)] * (context - len(selected))
        inputs, targets, flags = zip(*selected)
        x.append(list(inputs))
        y.append(list(targets))
        mask.append(list(flags))
    return x, y, mask
