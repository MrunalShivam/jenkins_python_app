import pandas as pd
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer

# df = pd.read_parquet("tweets.parquet")
df = pd.read_csv("tweets.csv")

vectorizer = TfidfVectorizer(max_features=100)

X = vectorizer.fit_transform(df["content"])

tfidf = pd.DataFrame(
    X.toarray(),
    columns=vectorizer.get_feature_names_out()
)

tfidf.to_csv("tfidf.csv", index=False)

print("Shape:", X.shape)

length = df["content"].str.len()

plt.hist(length)

plt.title("Tweet Length")

plt.savefig("plot.png")

plt.show()