import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
'''
first worked on identifing the high swings and lowswings
problem faced now is that there are not the same number of high and lows
second issue is that how to identify the near buy high swing if low identified and the other way around

now i am thinking that i could first identify the high or low swings then find the nearest low or high swing respectively
using pandas dataframe

ya did that pandas dataframe and now i am goin to go on the next step of ploting the line.
got to learn about kelly criteria
ya the febonacci retracement done now i want to add a additional indicator for a stronger signal but without it still it should be solid
the summary at this point is
Avg R:R       : 7.05
Final capital : 7,879,867
Total return  : 687.99%
Total trades  : 442
Wins          : 184
Losses        : 258
Win rate      : 41.6%

after updating the code to go buy kellys criteria 𝑓=𝑊−(1−𝑊/𝑅)
Avg R:R       : 7.05
Final capital : 722,509
Total return  : 622.51%
Total trades  : 442
Wins          : 184
Losses        : 258
Win rate      : 41.6%
this is just better becuse it minimizes the risk of losing whole capital in a drawdown and still manages to get similar return
as in the case of the whole capital while risking it all

now lets add a aditional indicater to it to make the edge stronger
the one logic design issue i did was that sell and buy conditions are independent which means there can be a overlap and so
lets work on the solution
now i think i should allow hedging so now i need to update the capitall after each entry i make.
i got to know another flaw which was happending that the entry and exit were too close so could not capture the real story
after make the gap between them sufficient results are:
Avg R:R       : 7.05
Final capital : 1,497,350
Total return  : 1397.35%
Total trades  : 439
Wins          : 199
Losses        : 240
Win rate      : 45.3%
avg yearly return: 199.62%

now lets work on the hedging logic and then i will also take into account the slippage
hedging:
1. merge the sell and the buy dataframes an additional column of trade:buy/sell
2. sort them based on entry values
3. now instead of two different loops for buy and sell make one loop and based on buy/sell call the specific function.
4. one more condition block will be required to cheak weather the curent exit is after the next entry trade if so then it should be traded with the updated capital
\
i want to work on a different stratergies spent enough time on this
'''
def csv_data_file(start_date, end_date, candle_dur):
    ticker_symbol = "BTC-USD"
    data = yf.download(ticker_symbol, start=start_date, end=end_date, interval=candle_dur)
    data.to_csv("bitcoin_daily_candles.csv")

def cheak(hldata, k, j, find_high=True):
    """
    Returns 1 if the neighbor at (k-j) does NOT dominate the pivot at k.
    For highs: neighbor <= pivot  (pivot is a local max)
    For lows:  neighbor >= pivot  (pivot is a local min)
    """
    neighbor = hldata.iloc[k - j]
    pivot    = hldata.iloc[k]
    if find_high:
        return 1 if neighbor <= pivot else 0
    else:
        return 1 if neighbor >= pivot else 0


data = pd.read_csv('bitcoin_daily_candles.csv')
data = pd.read_csv('bitcoin_daily_candles.csv', skiprows=[1])
data = data[pd.to_numeric(data['Close'], errors='coerce').notna()].reset_index(drop=True)
data_close = pd.to_numeric(data['Close'], errors='coerce').reset_index(drop=True)
data_low   = pd.to_numeric(data['Low'],   errors='coerce').reset_index(drop=True)
data_high  = pd.to_numeric(data['High'],  errors='coerce').reset_index(drop=True)

buy_signal  = pd.DataFrame(columns=['low_swing', 'high_swing','sr_no_low_swing','sr_no_high_swing'])
sell_signal = pd.DataFrame(columns=['high_swing', 'low_swing','sr_no_high_swing','sr_no_low_swing'])

WING = 4   # number of candles on each side to confirm a swing


for k in range(WING, len(data_high) - WING):

    up1   = 0  # high-swing score at k
    down1 = 0  # low-swing score at k

    for j in range(1, WING + 1):
        up1   += cheak(data_high, k,  j, find_high=True)
        up1   += cheak(data_high, k, -j, find_high=True)
        down1 += cheak(data_low,  k,  j, find_high=False)
        down1 += cheak(data_low,  k, -j, find_high=False)

    #BUY setup: low swing at k, then find next high swing 
    if up1 == WING * 2:          # confirmed HIGH swing at k
        for i in range(k + WING, len(data_low) - WING):
            down2 = 0            # RESET every candidate candle
            for m in range(1, WING + 1):
                down2 += cheak(data_low, i,  m, find_high=False)
                down2 += cheak(data_low, i, -m, find_high=False)
            if down2 == WING * 2:   # found a confirmed LOW swing after the high
                sell_signal.loc[len(sell_signal)] = [data_high.iloc[k], data_low.iloc[i],k,i]
                break

    #SELL setup: high swing at k, then find next low swing 
    if down1 == WING * 2:        # confirmed LOW swing at k (for buy )
        for i in range(k + WING, len(data_high) - WING):
            up2 = 0              # RESET every candidate candle
            for m in range(1, WING + 1):
                up2 += cheak(data_high, i,  m, find_high=True)
                up2 += cheak(data_high, i, -m, find_high=True)
            if up2 == WING * 2:     # found a confirmed HIGH swing after the low
                buy_signal.loc[len(buy_signal)] = [data_low.iloc[k], data_high.iloc[i],k,i]
                break
#one thing i will do later is define a minimum distance between the points which is decided by i and k here.

#found the point to draw the line for the ploting the levels thereafter

#first lets do it for buy condition

capital=100000
intitial_capital=100000

p_l=[]
rr_ratio=[]
buy_trades= len(buy_signal)

trades=pd.DataFrame(columns=['trade','entry','exit'])

#buy 
for k in range(buy_trades):

    high=float(buy_signal['high_swing'].iloc[k])
    low=float(buy_signal['low_swing'].iloc[k])
    move=high-low

    #the important points
    golden_ratio = high - 0.618 * move  
    fifty_per    = high - 0.500 * move  

    
    target1 = high + 0.272 * move   # 127.2% 
    target2 = high + 0.618 * move   

    for i in range(int(buy_signal['sr_no_high_swing'].iloc[k]), len(data_close)):   
        close_price=float(data_close.iloc[i])

        if golden_ratio <= close_price <= (golden_ratio + 0.005 * golden_ratio):
            trade_capital=capital*0.31

            no_coins=trade_capital/close_price
            stoploss     = float(data_low.iloc[i]) - 0.01  * float(data_low.iloc[i])

            buying_price=close_price
            #two target issue how to not rigger first when it is already met 
            cond=0
            reward = (target1 - buying_price) * 0.5 + (target2 - buying_price) * 0.5
            risk   = buying_price - stoploss
            rr_ratio.append(reward / risk)
            
            for j in range(i+5,len(data_close)):
                if float(data_close.iloc[j])<=stoploss:
                    p_l.append(float(stoploss-buying_price)*no_coins)
                    capital+=float(stoploss-buying_price)*no_coins

                    trades.loc[len(trades)] = ['Buy',i,j]

                    break

                if cond==0:
                    if float(data_close.iloc[j])>=target1:
                        p_l.append((float(data_close.iloc[j])-buying_price)*no_coins*0.5)
                        capital+=((float(data_close.iloc[j])-buying_price)*no_coins*0.5)
                        cond=1

                elif cond==1:
                    if float(data_close.iloc[j])>=target2:
                        p_l.append((float(data_close.iloc[j])-buying_price)*no_coins*0.5)
                        capital+=((float(data_close.iloc[j])-buying_price)*no_coins*0.5)
                        trades.loc[len(trades)] = ['Buy',i,j]

                        break

                #end of data issues based on the data
                if j == len(data_close) - 1:       # ← add these 4 lines
                    if cond == 0:
                        p_l.append((float(data_close.iloc[j]) - buying_price) * no_coins)
                        capital+=((float(data_close.iloc[j]) - buying_price) * no_coins)
                    else:
                        p_l.append((float(data_close.iloc[j]) - buying_price) * no_coins * 0.5)
                        capital+=((float(data_close.iloc[j]) - buying_price) * no_coins * 0.5)
            break

#now lets do the same for selling
sell_trades= len(sell_signal)
for k in range(sell_trades):

    high=float(sell_signal['high_swing'].iloc[k])
    low=float(sell_signal['low_swing'].iloc[k])
    move=high-low

    #the important points
    golden_ratio = low + 0.618 * move  
    fifty_per    = low + 0.500 * move  

    
    target1 = low - 0.272 * move   # 127.2% 
    target2 = low - 0.618 * move   

    for i in range(int(sell_signal['sr_no_low_swing'].iloc[k]), len(data_close)):

        close_price=float(data_close.iloc[i])

        if (golden_ratio * 0.995) <= close_price <= golden_ratio:
            trade_capital=capital*0.31

            no_coins=trade_capital/close_price
            stoploss     = float(data_high.iloc[i]) + 0.01  * float(data_high.iloc[i])

            selling_price=close_price
            cond=0
            reward = (selling_price - target1) * 0.5 + (selling_price - target2) * 0.5
            risk   = stoploss - selling_price
            rr_ratio.append(reward / risk)
            for j in range(i+5,len(data_close)):
                if float(data_close.iloc[j])>=stoploss:
                    p_l.append((selling_price - stoploss) * no_coins)
                    capital+=((selling_price - stoploss) * no_coins)

                    trades.loc[len(trades)] = ['Sell',i,j]

                    break

                if cond==0:
                    if float(data_close.iloc[j])<=target1:
                        p_l.append((selling_price - float(data_close.iloc[j])) * no_coins * 0.5)
                        capital+=((selling_price - float(data_close.iloc[j])) * no_coins * 0.5)
                        cond=1

                elif cond==1:
                    if float(data_close.iloc[j])<=target2:
                        p_l.append((selling_price - float(data_close.iloc[j])) * no_coins * 0.5)
                        capital+=((selling_price - float(data_close.iloc[j])) * no_coins * 0.5)
                        trades.loc[len(trades)] = ['Buy',i,j]

                        break

                if j == len(data_close) - 1:     
                    if cond == 0:
                        p_l.append((float(selling_price) - data_close.iloc[j]) * no_coins)
                        capital+=((float(selling_price) - data_close.iloc[j]) * no_coins)
                    else:
                        p_l.append((float(selling_price) - data_close.iloc[j]) * no_coins * 0.5)
                        capital+=((float(selling_price) - data_close.iloc[j]) * no_coins * 0.5)

            break

#now for tomorrow i need to implement kellys criteria and add the other strategies to make the edge more powerfull and shit i am doing it,
#did that


profit = sum(p_l)
wins   = sum(1 for x in p_l if x > 0)
losses = sum(1 for x in p_l if x < 0)
total  = len(p_l)

print(f"Avg R:R       : {sum(rr_ratio)/len(rr_ratio):.2f}")
print(f"Final capital : {capital :,.0f}")
print(f"Total return  : {((capital) / intitial_capital - 1) * 100:.2f}%")
print(f"Total trades  : {total}")
print(f"Wins          : {wins}")
print(f"Losses        : {losses}")
print(f"Win rate      : {wins/total*100:.1f}%" if total else "No trades")
print(f'avg yearly return: {((capital) / intitial_capital - 1) * (100/7):.2f}%')
print(f"Buy & Hold return: {(float(data_close.iloc[-1]) / float(data_close.iloc[0]) - 1) * 100:.2f}%")

fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10))

ax1.plot(data_close.values, color='orange', linewidth=0.8)
ax1.set_title('BTC-USD closing price')
ax1.set_ylabel('BTC price (USD)')
ax1.grid(alpha=0.3)

ax2.bar(range(len(p_l)), p_l, color=['green' if x > 0 else 'red' for x in p_l])
ax2.axhline(0, color='white', linewidth=0.6)
ax2.set_title('Per-trade P&L')
ax2.set_ylabel('P&L')
ax2.grid(alpha=0.3)

running = intitial_capital
capital_curve = [intitial_capital]
for x in p_l:
    running += x
    capital_curve.append(running)
ax3.plot(capital_curve, color='steelblue', linewidth=1.0, label='Strategy capital')
ax3.axhline(y=intitial_capital, color='gray', linewidth=0.8, linestyle='--', label='Initial capital')
ax3.set_title('Capital over time')
ax3.set_ylabel('Capital (USD)')
ax3.legend(fontsize=8)
ax3.grid(alpha=0.3)

plt.tight_layout()
plt.show()
