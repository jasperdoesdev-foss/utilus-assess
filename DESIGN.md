# Data analytics tool design

Using this tool, various analytics can be performed over datasets. The responsibilities of this tool are:
- Reading data
- Calculating analytical metrics
- Presenting the results

To that end, it follows a design similar to webapps:
- Models are all defined in the `models` subpackage
- Models can be read using specific services
- Metrics can be calculated using other services
- The presentation layer is simple; just printing results to a terminal.

The flow of data is as follows:
- Data is read by a reader
- Using Pydantic, the data is validated and transformed into a Pydantic model 
- Models are passed into calculations. They are converted to dataframes before performing any calculations.
- The performed calculations are returned and can be saved in a json file.

## Adding more metrics

Adding metrics is done by:
1. Converting models into pandas dataframes
2. Writing the calculation functions for the metrics

## Assumptions
1. The amount of customers/subscriptions are small enough that they do not have to be streamed or chunked 
2. Duplicates: a single client can only register once. Duplicates are errors. We assume to keep the last.
3. Country is a nullable field (it missing does not indicate an error).