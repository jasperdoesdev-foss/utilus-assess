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
