
import logging
logging.basicConfig(level=logging.INFO)


def main():
    from utilus_assessment.services.customer_reader import CustomerFileReader
    reader = CustomerFileReader(
        "../../input_data/customers.csv",
    )
    customers = reader.read()
    print(customers)


if __name__ == '__main__':
    main()
