import pandas as pd
import numpy as np


class DataCleaner:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()

    # -------------------------------
    # 1. Standardize column names
    # -------------------------------
    def standardize_columns(self):
        self.df.columns = (
            self.df.columns
            .str.strip()
            .str.lower()
            .str.replace(' ', '_')
            .str.replace('(', '', regex=False)
            .str.replace(')', '', regex=False)
        )
        return self

    # -------------------------------
    # 2. Remove duplicates
    # -------------------------------
    def drop_duplicates(self):
        self.df = self.df.drop_duplicates()
        return self

    # -------------------------------
    # 3. Clean 'rate' column
    # -------------------------------
    def clean_rate_column(self):
        if 'rate' in self.df.columns:
            self.df['rate'] = self.df['rate'].astype(str)

            # remove "/5"
            self.df['rate'] = self.df['rate'].str.replace('/5', '', regex=False)

            # replace invalid values
            self.df['rate'] = self.df['rate'].replace(['NEW', '-', ''], np.nan)

            # convert to numeric
            self.df['rate'] = pd.to_numeric(self.df['rate'], errors='coerce')

        return self

    # -------------------------------
    # 4. Clean cost column
    # -------------------------------
    def clean_cost_column(self):
        col = 'approx_costfor_two_people'

        if col in self.df.columns:
            self.df[col] = (
                self.df[col]
                .astype(str)
                .str.replace(',', '', regex=False)
            )

            self.df[col] = pd.to_numeric(self.df[col], errors='coerce')

        return self

    # -------------------------------
    # 5. Handle missing values
    # -------------------------------
    def handle_missing(self):
        # Drop columns with more than 50% missing values
        threshold = len(self.df) * 0.5
        self.df = self.df.dropna(thresh=threshold, axis=1)

        # Fill numeric columns with median
        num_cols = self.df.select_dtypes(include=np.number).columns
        self.df[num_cols] = self.df[num_cols].fillna(self.df[num_cols].median())

        # Fill categorical columns with "Unknown"
        cat_cols = self.df.select_dtypes(include='object').columns
        self.df[cat_cols] = self.df[cat_cols].fillna("Unknown")

        return self

    # -------------------------------
    # 6. Remove outliers (IQR method)
    # -------------------------------
    def remove_outliers(self, column):
        if column in self.df.columns:
            Q1 = self.df[column].quantile(0.25)
            Q3 = self.df[column].quantile(0.75)
            IQR = Q3 - Q1

            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR

            self.df = self.df[
                (self.df[column] >= lower) &
                (self.df[column] <= upper)
            ]

        return self

    # -------------------------------
    # 7. Get cleaned data
    # -------------------------------
    def get_data(self):
        return self.df