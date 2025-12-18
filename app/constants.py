db_username = "starfreight"
db_password = "TGFrZXNhbmRUcmVlcyNHdW5zJlJvc2Vz"
db_host = "10.0.0.5"
db_port = "5555"
db_name= "sparkTruck"

way_bill_sequence_query = "SELECT nextval('waybill_number_seq')"

API_SECRET_KEY = "unzxclmcvhkm7993u3dbcnco8e7stiuplbm845dcmngu"

html_content = lambda default_dt, next_way:  f"""
    <!doctype html>
    <html>
        <head>
            <meta charset="utf-8"/>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>
                Submit Freight
            </title>
            <style>
                .required::after {{
                content: " *";
                color: red;
                }}
            </style>
        </head>
        <body>
            <h1>Submit Freight Details</h1>
            <form action="/submit" method="post">
                    <label class="required" for="freight_date">Freight Timestamp</label><br/>
                    <input type="datetime-local" id="freight_date" name="freight_date" value="{default_dt}" required/><br/><br/>
                    
                    <label class="required" for ="way_bill_number">Way Bill Number</label>
                    <input type="text" id="way_bill_number" name="way_bill_number" value="SSST{next_way}" readonly/><br/><br/>
                    
                    <label class="required" for="mill_name">Mill Name:</label>
                    <input type="text" id="mill_name" name="mill_name" required/><br/><br/>

                    <label for="mill_place">Mill Place:</label>
                    <input type="text" id="mill_place" name="mill_place"/><br/><br/>

                    <label class="required" for="farmer_name">Farmer Name:</label>
                    <input type="text" id="farmer_name" name="farmer_name" required/><br/><br/>

                    <label for="farmer_place">Farmer Place:</label>
                    <input type="text" id="farmer_place" name="farmer_place"/><br/><br/>

                    <label class="required" for="truck_number">Truck Number:</label>
                    <input type="text" id="truck_number" name="truck_number" required/><br/><br/>

                    <label for="paddy_variety">Paddy Variety:</label>
                    <input type="text" id="paddy_variety" name="paddy_variety"/><br/><br/>

                    <label class="required" for="quantity">Bags Quantity:</label>
                    <input type="number" id="quantity" name="quantity" required/><br/><br/>

                    <label for="weight">Weight (in kg):</label>
                    <input type="number" id="weight" name="weight"/><br/><br/>

                    <label class="required" for="rate">Rate (per bag):</label>
                    <input type="number" id="rate" name="rate" required/><br/><br/>

                    <label for="cess">Cess:</label>
                    <input type="number" id="cess" name="cess"/><br/><br/>

                    <label for="truck_freight">Truck Freight:</label>
                    <input type="number" id="truck_freight" name="truck_freight"/><br/><br/>

                    <label for="truck_freight_advance_paid">Truck Freight Advance Paid:</label>
                    <input type="number" id="truck_freight_advance_paid" name="truck_freight_advance_paid"/><br/><br/>

                    <label for="truck_freight_balance">Truck Freight Balance:</label>
                    <input type="number" id="truck_freight_balance" name="truck_freight_balance"/><br/><br/>

                    <label class="required" for="driver_name">Driver Name:</label>
                    <input type="text" id="driver_name" name="driver_name" required/><br/><br/>

                    <label for="driver_contact">Driver Contact:</label>
                    <input type="text" id="driver_contact" name="driver_contact"/><br/><br/>

                    <label for="remark">Remark:</label><br/>
                    <textarea id="remark" name="remark" rows="4" cols="50"></textarea><br/><br/>

                    <input type="submit" value="Submit"/>

            </form>
        </body>
    </html>
    """