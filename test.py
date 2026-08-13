from src.utils import load_messages

df = load_messages("data/messages.csv")

print(df.head())
print()
print(df.columns.tolist())
print()
print("Rows:", len(df))