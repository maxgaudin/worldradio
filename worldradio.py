
from pyradios import RadioBrowser
import pandas as pd
import plotly.graph_objects as go
import requests
import dash
from dash import html, dcc, callback, Input, Output, State, Dash, ctx
from dash.exceptions import PreventUpdate

# styles 
teal = '#5f9ea0'
white = "#f9fbfb"
stickyFooter =  {'width': '100%', 'margin-bottom': '120px'}
stationInfo  =  {
                'margin':'auto', 'width': '50%', 'text-align':'center',   # this centers the station info
                'font-family':'monospace', 'font-size':20, 'font-weight':'bold', 'color':teal # font color/size
                }
centerText=  { 'margin': 'auto', 'width': '50%', 'text-align':'center', 'padding': '1%'}
heroText = {
            'margin': 'auto',
            'width': '70%',
            'text-align': 'center',
            'padding': '1rem 1rem 0.5rem',
            'font-family': 'Trebuchet MS, sans-serif'
}
dropdownWrap = {
            'margin': '0 auto 0.75rem',
            'width': 'min(760px, 88%)'
}
playerBar = {
            'position': 'fixed',
            'left': '0',
            'right': '0',
            'bottom': '0',
            'display': 'flex',
            'justify-content': 'space-between',
            'align-items': 'center',
            'gap': '1rem',
            'padding': '0.8rem 1rem',
            'background': '#0f1f2a',
            'color': white,
            'border-top': f'2px solid {teal}',
            'z-index': '1000',
            'flex-wrap': 'wrap'
}
controlButton = {
            'background': teal,
            'color': white,
            'border': 'none',
            'border-radius': '6px',
            'padding': '0.45rem 0.8rem',
            'font-weight': '600',
            'cursor': 'pointer'
}


app = Dash(__name__, use_pages=True, pages_folder='')
app.title = 'Elsewhere Radio'
app._favicon = ("icons8-radio-emoji-32.png")
server = app.server
rb = RadioBrowser()



# put all the countries from the radio api into a dataframe
countries = rb.countries()
stations = {}
df = pd.DataFrame(columns = ['countrycode', 'country'])
for country in countries:
    code = country["iso_3166_1"]
    countryName = country["name"]
    numStations = country["stationcount"]
    if numStations > 0:
        row = pd.DataFrame ( [[code, countryName]], columns = ['countrycode', 'country'])
        df = pd.concat([df, row])

country_options = [
    {"label": row["country"], "value": row["countrycode"]}
    for _, row in df.sort_values("country").iterrows()
]



# place one marker per country
f = go.FigureWidget()
f.add_scattergeo(
    False, 
    locationmode="country names",
    locations=df["country"], 
    mode="markers",
    customdata=df["countrycode"]
)

# display country lines
f.update_geos(showcountries=True)

# no margin on map
f.update_layout(margin={"r":0,"t":0,"l":0,"b":0})

# set color and size of dots
numCountries = len(df)
scatter = f.data[0]
scatter.marker.color=[teal] * numCountries
scatter.marker.size=[10] * numCountries



def layout(country="", station_id=0):
    return html.Div([
        dcc.Input(type='hidden', id='station-num', value=station_id),
        dcc.Input(type='hidden', id='country-code', value=country),
        dcc.Location(id='share-url', refresh=False),
        html.Div([
            html.H1('Elsewhere Radio', style={'margin-bottom': '0.3rem'}),
            html.P('Pick a country to start listening.', style={'font-size': '1.25rem', 'font-weight': '700', 'color': teal}),
        ], style=heroText),
        html.Div([
            dcc.Dropdown(
                id='country-dropdown',
                options=country_options,
                value=country if country else None,
                placeholder='Or choose a country from the list',
                clearable=True,
                style={'font-family': 'Trebuchet MS, sans-serif'}
            ),
        ], style=dropdownWrap),
        dcc.Graph(
            id='basic-interactions',
            figure=f,
            style={'height': '68vh'}
        ),
        html.P(['Listen to internet radio stations from around the world.'], 
        style=centerText),
        html.P(['Radio stations may take up to 5 seconds to start playing. After 5 seconds, click the country again to try a different station. Some countries may not have any working stations.'], 
        style=centerText),
        html.Div(id="loading-output-2", style={'display': 'none'}),
        html.Audio(id='playing', autoPlay=True, controls=False, style={'display': 'none'}),
        html.Div(id="audio-control-js", style={'display': 'none'}),
        html.Div(id="audio-volume-js", style={'display': 'none'}),
        html.Footer( 
            html.A(
                children = [    
                    html.P(
                        ['elsewhere radio is an open source application'], 
                        style=centerText
                    )],
                href="https://github.com/katyaslepoy1/worldradio"
            ),
            style=stickyFooter
        ),
        html.Div([
            html.Div([
                html.Span(id='player-flag', children='🌍', style={'font-size': '1.6rem', 'margin-right': '0.5rem'}),
                html.Div([
                    html.Div(id='player-station', children='No station selected', style={'font-weight': '700'}),
                    dcc.Loading(
                        type='dot',
                        color=teal,
                        children=html.Div(id='player-status', children='Pick a country to start listening', style={'font-size': '0.92rem'})
                    )
                ])
            ], style={'display': 'flex', 'align-items': 'center', 'gap': '0.45rem', 'min-width': '240px', 'flex': '1'}),
            html.Div([
                html.Button('Play/Pause', id='play-pause-btn', n_clicks=0, style=controlButton),
                html.Button('Next station', id='next-station-btn', n_clicks=0, style=controlButton),
            ], style={'display': 'flex', 'gap': '0.5rem', 'align-items': 'center'}),
            html.Div([
                html.Label('Volume', style={'font-size': '0.85rem'}),
                dcc.Slider(id='volume-slider', min=0, max=1, step=0.05, value=0.8, marks=None, tooltip={'placement': 'top'})
            ], style={'width': '180px'})
        ], style=playerBar)
], style={'padding-bottom': '120px'})



# page design
dash.register_page("home", layout=layout, path="/")
app.layout = html.Div(dash.page_container)




cache = {}
def country_code_to_flag(countrycode):
    if not countrycode or len(countrycode) != 2:
        return "🌍"
    return "".join(chr(ord(char) + 127397) for char in countrycode.upper())

# play station when country is clicked
@app.callback(
    Output('basic-interactions', 'clickData'),
    Output('playing', 'src'),
    Output('country-code', 'value'),
    Output('station-num', 'value'),
    Output('share-url', 'search'),
    Output("player-flag", "children"),
    Output("player-station", "children"),
    Output("player-status", "children"),

    Input('basic-interactions', 'clickData'),
    Input('next-station-btn', 'n_clicks'),
    Input('country-dropdown', 'value'),
    State('country-code', 'value'),
    State('station-num', 'value'),
    prevent_initial_call=True
)
def play_station(clickData, next_clicks, selected_country, countrycode, station):
    triggered = ctx.triggered_id
    if not countrycode:
        countrycode = ""

    if station in [None, ""]:
        i = 0
    else:
        i = int(station)

    if triggered == "basic-interactions":
        if clickData is None:
            raise PreventUpdate
        clicked = clickData['points'][0]
        clickedCountry = clicked['customdata']
        if clickedCountry != countrycode:
            i = 0
        else:
            i += 1
        countrycode = clickedCountry
    elif triggered == "next-station-btn":
        if countrycode == "":
            raise PreventUpdate
        i += 1
    elif triggered == "country-dropdown":
        if not selected_country:
            raise PreventUpdate
        if selected_country != countrycode:
            i = 0
        else:
            i += 1
        countrycode = selected_country
    else:
        raise PreventUpdate

    # this call is expensive so just do it the first time
    if countrycode not in cache:
        countryStations = rb.stations_by_countrycode(countrycode)
        numStations = len(countryStations)
        cache[countrycode] = [countryStations, numStations]
        
    else:
        countryStations = cache[countrycode][0]
        numStations = cache[countrycode][1]

    if numStations == 0:
        no_stations = "This country has no working stations right now :("
        return None, "", countrycode, 0, "", country_code_to_flag(countrycode), no_stations, "Unavailable"

    status_code = 0
    fail = -1
    while status_code != 200:

        fail += 1
        if fail == numStations:
            no_stations = "This country has no working stations right now :("
            return None, "", countrycode, i, "", country_code_to_flag(countrycode), no_stations, "Unavailable"
 
        i = i % numStations
    
        # pull station url
        station = countryStations[i]
        url = station['url']
        
        # skip station
        if "abdulbasit" in  station['name'].lower():
            i += 1
            continue
        try:
            r = requests.get(url, stream=True, timeout=5)
            status_code = r.status_code
        except:
            i += 1
            continue

        # redirect if necessary
        if status_code == 302:
            url = r.headers['Location']
            r = requests.get(url, stream=True, timeout=5)
            status_code = r.status_code

        
        if status_code == 200: # request is good we still get bad streams
            r = requests.get(url, stream=True, timeout=5)
            content = b""
            for line in r.iter_content(1): # pull the first chunk to test
                content = line
                break
            if  b'\xff' not in content: # this is the start of a good stream?
                # just fail if the stream isnt returning anything good
                status_code = 0
                i += 1
                continue
            break
        i += 1

    # save info of station playing to display on bottom
    countryName = station['country']
    stationName = station['name']

    display_info = "{} {}".format(countryName, stationName)
    share_url =  '?country={}&station_id={}'.format(countrycode, i)
    # reset clickData so we can click same button twice
    return None, url, countrycode, i, share_url, country_code_to_flag(countrycode), display_info, "Live"


@app.callback(
    Output('country-dropdown', 'value'),
    Input('country-code', 'value'),
    prevent_initial_call=True
)
def sync_country_dropdown(countrycode):
    return countrycode if countrycode else None


app.clientside_callback(
    """
    function(n_clicks) {
        const audio = document.getElementById("playing");
        if (!audio || !n_clicks) {
            return "";
        }
        if (audio.paused) {
            audio.play();
        } else {
            audio.pause();
        }
        return "";
    }
    """,
    Output("audio-control-js", "children"),
    Input("play-pause-btn", "n_clicks"),
    prevent_initial_call=True
)


app.clientside_callback(
    """
    function(volume) {
        const audio = document.getElementById("playing");
        if (audio && volume !== null) {
            audio.volume = volume;
        }
        return "";
    }
    """,
    Output("audio-volume-js", "children"),
    Input("volume-slider", "value")
)


if __name__ == '__main__':
    app.run(debug=True, dev_tools_ui=False)
