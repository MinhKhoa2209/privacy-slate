# Privacy Slate: presentation script (about 11 minutes)

Text in square brackets is an action, not something to say.

**Before you start:** run `run_local\start_app.bat`, open the **Evaluation** page in a second tab, open `train_sample_200.csv` in Excel, and have the folder `data\samples\docx` ready.

---

## 1. The problem

Good morning, everyone. Our project is **Privacy Slate: finding and masking personal data in English text**.

Picture something many of us already do: we paste a customer's e-mail into an AI tool and ask for a summary. That e-mail has a name, a card number and a bank account in it. All of it has just gone to a server we don't control.

Privacy Slate covers the step right before that. It finds personal data, lets you review it, and gives you a masked copy. Everything runs on your own computer.

In NLP terms this is **named-entity recognition**. A text goes in. For each piece of personal data, out come its start, its end and its type.

*To learn that, a model needs examples where the answers are already marked.*

## 2. The dataset

[Show `train_sample_200.csv`.]

We used **Nemotron-PII from NVIDIA**, published on Hugging Face under a CC BY 4.0 license. Our version has 200,000 English documents: 100,000 for training and 100,000 for testing. The documents are synthetic, so we can train on personal data without using anyone's real details.

Each row has nine columns. Three of them matter for training:

- **`text`** is the document, the model's input.
- **`spans`** holds the answers: where each item starts, where it ends, and what it is.
- **`uid`** identifies the document. We need it to split the data correctly.

[Point to the first row.]

In the first row, the text says "I, Jason, am applying…", and `spans` tells us that characters 3 to 8 are a first name.

*The raw data isn't ready to use, though. Some labels are misplaced, some documents are near copies, and one kind of data can be split over several labels.*

## 3. Preparing the data

There are five steps, and the order matters.

**First, we locked the test set.** We took 3,000 documents from the official test file, removed anything too close to the training data, and recorded a checksum. Doing this first means we can't tune the model to the exam, even by accident.

**Second, we merged labels.** The dataset has 55 fine-grained labels. We mapped 16 of them to **nine types**: names, e-mails, phone numbers, addresses, birth dates, government IDs, credit cards, bank accounts and IP addresses. Social security and tax numbers share one type because they look exactly the same.

**Third, we cleaned.** Documents with misplaced labels were dropped, and so were labels such as an "e-mail" without an @ sign.

**Fourth, we split the text into tokens** and checked that every label lines up with them.

**Fifth, we separated training from validation by `uid`.** Each document exists in a US and an international variant. Had one landed in training and its twin in validation, our scores would have looked better than they are.

That leaves **92,394 training documents** with over 217,000 labels, and 2,996 for validation.

We did not lowercase, remove stop words or stem. The app has to mask exact characters, so even a small change to the text would shift every position after it.

*The data is clean now, but it's still words, and a neural network only works with numbers.*

## 4. How the model reads text

[Show the diagram in the README.]

The model has three layers, and each answers one question.

**What is this word?** We describe every word in two ways. One is a FastText vector that we trained ourselves, so words used in similar contexts get similar vectors. The other is its form: prefix, suffix and shape. That gives the model a clue even for a name it has never seen.

**What is around it?** "May" can be a person or a month. Nine digits can be a bank account or an order number. Only context can tell. A four-layer convolutional network lets each word see about four words on either side.

**Is it part of an entity?** A transition-based parser reads from left to right and decides at each word whether to start, continue or close an entity. That's how we get "Sarah Johnson" as one name and not as two words.

*At the start, all the weights are random. So how did we train them, and how did we choose the setup?*

## 5. Training and selection

We trained from scratch with spaCy on a GPU, without any pretrained weights. We changed one thing at a time, under a rule we wrote down in advance: a change stays only if it adds at least 0.1 points of F1 on validation.

An earlier round with three types gave us the recipe. The full training data added almost 3.7 points. Our own word vectors and a better learning-rate schedule added about 0.2 each.

We then applied that recipe to all nine types:

| Experiment | Validation F1 | Decision |
|---|---:|---|
| Nine types, 10,000 steps | 97.89% | baseline |
| Extra labels to tell numbers apart | 97.75% | dropped |
| 20,000 steps | **98.26%** | kept |

The second row is worth a comment. We expected the extra labels to reduce confusion between numbers. They made things slightly worse, so we removed them.

*A good model isn't an app yet.*

## 6. From model to app

The app reads pasted text, Word files and PDFs, with OCR for scans. It normalizes accented characters and runs the model. A few rules then catch what the model may miss, such as a date right after "born on".

It also checks the language. The model only reads English, so the app warns you when it sees something else. Otherwise "nothing found" could easily be mistaken for "safe".

*So how accurate is it?*

## 7. Results

[Switch to the Evaluation page.]

**Precision** is how much of what we masked was right. **Recall** is how much of what should be masked we actually found. **F1** combines the two. An item counts only if its start, end and type all match.

On the 3,000 locked documents, scored once, we reached an **F1 of 97.83%**, with 98.0% precision and 97.7% recall.

E-mails and card numbers score highest because their format is so clear. Government IDs are the hardest, at 94.6%. When we looked at validation errors for that type, 15 of the 23 "false alarms" were real social security numbers that the dataset had left unlabeled.

We also asked whether going from three types to nine had cost us anything. We ran the old and new models on the same documents. For names, e-mails and phone numbers, F1 was 98.20% before and 98.21% now. We added six types with no measurable loss.

*Let's see it on a real example.*

## 8. Demo

[On the Review page, choose the "Support e-mail" example and press "Search text".]

A customer was charged twice. The app finds the name, card, account, phone number and e-mail.

[Point to "order 8841-22" and "14 October 2026".]

The order number and the date are left alone. They're numbers too, but the context shows they aren't personal data.

[Clear one checkbox and open the "Masked" tab.]

You have the final say on every item. Thomas Reed appears twice and gets the same label both times, so the text still makes sense.

[Open the "..." menu, choose "Replace document", upload `01_employment_contract.docx`, press "Search text", then "Preview and export", and download the DOCX.]

With a Word file, you get a masked Word file back with its formatting, including tables, headers and footers.

## 9. Limits and conclusion

There are three limits to keep in mind. Our data is synthetic, so real documents may be harder. The app reads only English, and it misses names from cultures that are rare in the data more often. And no model finds everything, which is why the review step is there.

Next, we would like to test on real documents and train on a wider range of names.

To sum up, we took one NLP problem all the way: data, preparation, representation, training, evaluation, and an app that runs on a laptop. Thank you for listening. We're happy to take questions.
