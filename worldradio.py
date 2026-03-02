
from pyradios import RadioBrowser
import pandas as pd
import plotly.graph_objects as go
import requests
import random
import dash
from dash import html, dcc, callback, Input, Output, State, Dash, ctx
from dash.exceptions import PreventUpdate

# styles 
teal = '#25d366'
white = "#f7f9fa"
stickyFooter =  {'width': '100%', 'margin-bottom': '80px'}
stationInfo  =  {
                'margin':'auto', 'width': '50%', 'text-align':'center',   # this centers the station info
                'font-family':'monospace', 'font-size':20, 'font-weight':'bold', 'color':teal # font color/size
                }
centerText=  { 'margin': 'auto', 'width': '50%', 'text-align':'center', 'padding': '1%'}
heroText = {
            'margin': 'auto',
            'width': '70%',
            'text-align': 'center',
            'padding': '1rem 1rem 0.5rem'
}
dropdownWrap = {
            'margin': '0 auto 0.75rem',
            'width': 'fit-content',
            'max-width': '92%'
}
playerBar = {
            'position': 'fixed',
            'left': '0',
            'right': '0',
            'bottom': '0',
            'display': 'flex',
            'justify-content': 'center',
            'align-items': 'center',
            'gap': '1rem',
            'padding': '6px 0',
            'background': '#0b141a',
            'color': white,
            'border-top': f'1px solid #26323a',
            'z-index': '1000',
            'flex-wrap': 'nowrap'
}
controlButton = {
            'background': 'transparent',
            'color': white,
            'border': 'none',
            'border-radius': '999px',
            'padding': '0.25rem 0.4rem',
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
total_stations = 0
for country in countries:
    code = country["iso_3166_1"]
    countryName = country["name"]
    numStations = country["stationcount"]
    total_stations += numStations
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

# display country lines and keep geo layer transparent so page background shows through
f.update_geos(
    showframe=False,
    showcountries=True,
    countrycolor="rgba(17,27,33,0.45)",
    showcoastlines=True,
    coastlinecolor="rgba(17,27,33,0.35)",
    showland=False,
    showocean=True,
    oceancolor="#c9def3",
    showlakes=False,
    bgcolor="rgba(0,0,0,0)",
)

# no margin on map
f.update_layout(
    template=None,
    margin={"r":0,"t":0,"l":0,"b":0},
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)"
)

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
            html.P(
                'Listen to internet radio stations from around the world.',
                style={'font-size': '1rem', 'margin': '0.2rem 0 0.2rem'}
            ),
            html.P('Pick a country to start listening.', style={'font-size': '1.25rem', 'font-weight': '700', 'color': teal}),
        ], style=heroText, className='hero-block'),
        html.Div([
            dcc.Dropdown(
                id='country-dropdown',
                options=country_options,
                value=country if country else None,
                placeholder='Or choose a country from the list',
                clearable=True,
                style={'width': 'fit-content', 'min-width': '220px'}
            ),
            html.Button('Random station', id='random-station-btn', n_clicks=0, className='random-station-btn'),
        ], style=dropdownWrap, className='dropdown-wrap'),
        dcc.Graph(
            id='basic-interactions',
            figure=f,
            style={'height': '68vh'},
            className='map-graph',
            config={'displayModeBar': False}
        ),
        html.P(['Radio stations may take up to 5 seconds to start playing. After 5 seconds, click the country again to try a different station. Some countries may not have any working stations.'], 
        style=centerText, className='center-copy'),
        html.Div(id="loading-output-2", style={'display': 'none'}),
        html.Audio(id='playing', autoPlay=True, controls=False, style={'display': 'none'}),
        html.Div(id="audio-control-js", style={'display': 'none'}),
        html.Div(id="audio-volume-js", style={'display': 'none'}),
        html.Footer(
            html.P(
                [
                    'Elsewhere Radio is ',
                    html.A(
                        'open source',
                        href="https://github.com/katyaslepoy1/worldradio"
                        ,
                        className='footer-inline-link'
                    ),
                ],
                style={
                    'text-align': 'center',
                    'margin': '0 auto',
                    'padding': '0.15rem 0',
                    'width': 'fit-content'
                }
            ),
            style=stickyFooter
        ),
        html.Div([
            html.Div([
                html.Div([
                    html.Div(id='player-flag', children='🌍', className='cover-flag'),
                    html.Div([
                        html.Div(id='player-station', children='No station selected', style={'font-weight': '700'}, className='track-title'),
                        dcc.Loading(
                            type='dot',
                            color=teal,
                            children=html.Div(id='player-status', children='Pick a country to start listening', style={'font-size': '0.85rem'}, className='player-status')
                        )
                    ])
                ], style={'display': 'flex', 'align-items': 'center', 'gap': '0.65rem', 'min-width': '240px'}, className='player-meta'),
                html.Div([
                    html.Div([
                        html.Button(
                            html.Img(src='/assets/icon-shuffle.svg', alt='Shuffle', className='btn-icon'),
                            id='shuffle-btn',
                            n_clicks=0,
                            style=controlButton,
                            className='icon-btn'
                        ),
                        html.Button(
                            html.Img(src='/assets/icon-backward.svg', alt='Previous station', className='btn-icon'),
                            id='prev-station-btn',
                            n_clicks=0,
                            style=controlButton,
                            className='icon-btn'
                        ),
                        html.Button(
                            html.Img(src='/assets/icon-play.svg', id='play-pause-icon', alt='Play or pause', className='btn-icon primary-icon'),
                            id='play-pause-btn',
                            n_clicks=0,
                            style=controlButton,
                            className='icon-btn primary'
                        ),
                        html.Button(
                            html.Img(src='/assets/icon-forward.svg', alt='Next station', className='btn-icon'),
                            id='next-station-btn',
                            n_clicks=0,
                            style=controlButton,
                            className='icon-btn'
                        ),
                    ], className='player-controls')
                ], className='player-center'),
                html.Div([
                    html.Img(src='/assets/icon-speaker-wave.svg', alt='Volume', className='volume-icon'),
                    dcc.Slider(id='volume-slider', min=0, max=1, step=0.05, value=0.8, marks=None, tooltip={'placement': 'top'})
                ], style={'width': '190px'}, className='player-volume')
            ], className='player-bar-inner')
        ], style=playerBar, className='player-bar')
], style={'padding-bottom': '120px'}, className='app-shell')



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
    Input('prev-station-btn', 'n_clicks'),
    Input('next-station-btn', 'n_clicks'),
    Input('random-station-btn', 'n_clicks'),
    Input('country-dropdown', 'value'),
    State('country-code', 'value'),
    State('station-num', 'value'),
    prevent_initial_call=True
)
def play_station(clickData, prev_clicks, next_clicks, random_clicks, selected_country, countrycode, station):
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
    elif triggered == "prev-station-btn":
        if countrycode == "":
            raise PreventUpdate
        i -= 1
    elif triggered == "country-dropdown":
        if not selected_country:
            raise PreventUpdate
        if selected_country != countrycode:
            i = 0
        else:
            i += 1
        countrycode = selected_country
    elif triggered == "random-station-btn":
        if len(df) == 0:
            raise PreventUpdate
        countrycode = random.choice(df["countrycode"].tolist())
        if countrycode not in cache:
            countryStations = rb.stations_by_countrycode(countrycode)
            numStations = len(countryStations)
            cache[countrycode] = [countryStations, numStations]
        else:
            countryStations = cache[countrycode][0]
            numStations = cache[countrycode][1]
        if numStations == 0:
            i = 0
        else:
            i = random.randint(0, numStations - 1)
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
    function(n_clicks, src) {
        const triggered = (dash_clientside.callback_context.triggered[0] || {}).prop_id || "";
        const audio = document.getElementById("playing");
        if (triggered === "playing.src") {
            if (src) {
                return ["", "/assets/icon-pause.svg"];
            }
            return ["", "/assets/icon-play.svg"];
        }
        if (!audio || !n_clicks) {
            return ["", "/assets/icon-play.svg"];
        }
        if (audio.paused) {
            audio.play();
            return ["", "/assets/icon-pause.svg"];
        } else {
            audio.pause();
            return ["", "/assets/icon-play.svg"];
        }
    }
    """,
    Output("audio-control-js", "children"),
    Output("play-pause-icon", "src"),
    Input("play-pause-btn", "n_clicks"),
    Input("playing", "src"),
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
